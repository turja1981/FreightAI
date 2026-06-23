"""
ERP tool — calls the FreightAI ERP microservice (port 8001) via HTTP.
Falls back to local JSON files if the ERP service is unreachable.

Service account: freightai-service / service-secret (role: erp_service)
Permissions:     read_inventory, read_po, read_claims, write_claims
"""
import json
import threading
from pathlib import Path
from typing import Any, Optional

import httpx

from backend.config import settings

_DATA_DIR = Path(__file__).parent.parent / "data"
_token_lock = threading.Lock()
_cached_token: Optional[str] = None


# ── Service-account token management ─────────────────────────────────────────

def _fetch_service_token() -> Optional[str]:
    """Obtain a JWT from the ERP service using the FreightAI service account."""
    try:
        resp = httpx.post(
            f"{settings.erp_service_url}/api/auth/token",
            json={
                "username": settings.erp_service_user,
                "password": settings.erp_service_password,
            },
            timeout=5.0,
        )
        resp.raise_for_status()
        return resp.json()["access_token"]
    except Exception:
        return None


def _get_token() -> Optional[str]:
    global _cached_token
    with _token_lock:
        if _cached_token is None:
            _cached_token = _fetch_service_token()
        return _cached_token


def _invalidate_token() -> None:
    global _cached_token
    with _token_lock:
        _cached_token = None


def _erp_get(path: str, params: Optional[dict] = None) -> Optional[Any]:
    """Make an authenticated GET to the ERP service. Returns None on failure."""
    token = _get_token()
    if not token:
        return None
    try:
        resp = httpx.get(
            f"{settings.erp_service_url}{path}",
            params=params,
            headers={"Authorization": f"Bearer {token}"},
            timeout=8.0,
        )
        if resp.status_code == 401:
            _invalidate_token()
            return None
        resp.raise_for_status()
        return resp.json()
    except Exception:
        return None


def _erp_post(path: str, body: dict) -> Optional[Any]:
    """Make an authenticated POST to the ERP service. Returns None on failure."""
    token = _get_token()
    if not token:
        return None
    try:
        resp = httpx.post(
            f"{settings.erp_service_url}{path}",
            json=body,
            headers={"Authorization": f"Bearer {token}"},
            timeout=8.0,
        )
        if resp.status_code == 401:
            _invalidate_token()
            return None
        resp.raise_for_status()
        return resp.json()
    except Exception:
        return None


# ── Local JSON fallbacks ──────────────────────────────────────────────────────

def _load_local(filename: str) -> list[dict[str, Any]]:
    with open(_DATA_DIR / filename) as f:
        return json.load(f)


# ── Public API (called by InventoryAgent) ─────────────────────────────────────

def query_purchase_orders(vendor_id: Optional[str]) -> list[dict[str, Any]]:
    """Return POs for the vendor. Tries ERP service first, falls back to local JSON."""
    params = {"vendor_id": vendor_id} if vendor_id else {}
    result = _erp_get("/api/purchase-orders", params=params)
    if result is not None:
        return result

    # Fallback
    pos = _load_local("purchase_orders.json")
    return [p for p in pos if p.get("vendor_id") == vendor_id] if vendor_id else pos


def get_inventory_by_skus(skus: list[str]) -> list[dict[str, Any]]:
    """Return inventory records for matching SKUs."""
    results: list[dict[str, Any]] = []
    for sku in skus:
        item = _erp_get(f"/api/inventory/{sku}")
        if item:
            results.append(item)

    if results:
        return results

    # Fallback
    inventory = _load_local("inventory.json")
    sku_set = {s.upper() for s in skus}
    return [i for i in inventory if i["sku"].upper() in sku_set]


def search_inventory_by_name(keywords: list[str]) -> list[dict[str, Any]]:
    """Fuzzy search inventory by keyword."""
    query = " ".join(keywords)
    result = _erp_get("/api/inventory/search/by-name", params={"q": query})
    if result is not None:
        return result

    # Fallback
    inventory = _load_local("inventory.json")
    return [i for i in inventory if any(kw.lower() in i["name"].lower() for kw in keywords)]


def submit_claim_to_erp(claim_payload: dict) -> Optional[dict[str, Any]]:
    """Push a finalized FreightAI claim into the ERP system."""
    return _erp_post("/api/erp-claims", claim_payload)
