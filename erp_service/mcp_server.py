"""
FreightAI ERP MCP Server — Model Context Protocol server for ERP operations.

Exposes 10 tools across 4 domains:
  Claims    : submit_freight_claim, get_claim_by_id, list_erp_claims, update_claim_status
  SLA       : lookup_vendor_sla, search_sla_policies, check_claim_eligibility
  Inventory : get_inventory_by_sku, search_inventory_by_name, list_inventory
  POs       : get_purchase_order, list_purchase_orders

Transport: stdio (default) — spawned as subprocess by FreightAI agents.
           Run with --sse flag for HTTP SSE mode on port 8002.

Usage:
  python -m erp_service.mcp_server            # stdio (used by agents)
  python -m erp_service.mcp_server --sse      # SSE on port 8002
"""
import json
import os
import sys
from pathlib import Path
from typing import Optional, Any

import httpx
from mcp.server.fastmcp import FastMCP

# ── Config ────────────────────────────────────────────────────────────────────
ERP_BASE = os.getenv("ERP_SERVICE_URL", "http://localhost:8001")
ERP_USER = os.getenv("ERP_SERVICE_USER", "freightai-service")
ERP_PASS = os.getenv("ERP_SERVICE_PASSWORD", "secret")
_DATA_DIR = Path(__file__).parent / "data"

mcp = FastMCP(
    "FreightAI ERP",
    version="1.0.0",
    description=(
        "ERP tools for freight claim management, SLA policy lookup, "
        "inventory queries, and purchase order operations."
    ),
)

# ── Service-account HTTP client ───────────────────────────────────────────────

_token: Optional[str] = None


def _get_token() -> Optional[str]:
    global _token
    if _token:
        return _token
    try:
        resp = httpx.post(
            f"{ERP_BASE}/api/auth/token",
            json={"username": ERP_USER, "password": ERP_PASS},
            timeout=5.0,
        )
        resp.raise_for_status()
        _token = resp.json()["access_token"]
        return _token
    except Exception:
        return None


def _auth_headers() -> dict:
    t = _get_token()
    return {"Authorization": f"Bearer {t}"} if t else {}


def _erp_get(path: str, params: Optional[dict] = None) -> Any:
    try:
        resp = httpx.get(f"{ERP_BASE}{path}", params=params, headers=_auth_headers(), timeout=8.0)
        if resp.status_code == 401:
            global _token
            _token = None
            resp = httpx.get(f"{ERP_BASE}{path}", params=params, headers=_auth_headers(), timeout=8.0)
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        return {"error": str(exc), "erp_unavailable": True}


def _erp_post(path: str, body: dict) -> Any:
    try:
        resp = httpx.post(f"{ERP_BASE}{path}", json=body, headers=_auth_headers(), timeout=8.0)
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        return {"error": str(exc), "erp_unavailable": True}


def _erp_patch(path: str, body: dict) -> Any:
    try:
        resp = httpx.patch(f"{ERP_BASE}{path}", json=body, headers=_auth_headers(), timeout=8.0)
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        return {"error": str(exc), "erp_unavailable": True}


def _load_sla() -> list[dict]:
    sla_file = _DATA_DIR / "sla_policies.json"
    if sla_file.exists():
        return json.loads(sla_file.read_text())
    return []


def _load_local(filename: str) -> list[dict]:
    f = _DATA_DIR / filename
    return json.loads(f.read_text()) if f.exists() else []


# ── CLAIM TOOLS ───────────────────────────────────────────────────────────────

@mcp.tool()
def submit_freight_claim(
    claim_id: str,
    po_number: str,
    vendor_id: str,
    vendor_name: str,
    damage_severity: str,
    damage_types: list[str],
    affected_skus: list[dict],
    total_claim_value: float,
    alert_level: str,
    status: str,
    recommended_action: str,
    claim_narrative: str,
) -> dict:
    """
    Submit a finalized freight damage claim to the ERP system.
    Call this after damage assessment and SLA eligibility verification are complete.
    Returns the ERP claim record with erp_status='received' and erp_received_at timestamp.

    Args:
        claim_id: Unique claim identifier from the FreightAI pipeline (e.g. 'CLM-20240623-001')
        po_number: Purchase order number (e.g. 'PO-2024-0891')
        vendor_id: Vendor identifier (e.g. 'vendor_acme')
        vendor_name: Vendor display name (e.g. 'Acme Logistics Ltd')
        damage_severity: One of: low | medium | high | critical
        damage_types: List of damage types (e.g. ['crush damage', 'water damage'])
        affected_skus: List of dicts with sku, name, quantity_affected, unit_value
        total_claim_value: Total claim amount in USD
        alert_level: One of: info | warning | critical
        status: Claim status from AI pipeline (e.g. 'submitted')
        recommended_action: Recommended next action from AI analysis
        claim_narrative: Human-readable summary of the claim
    """
    return _erp_post("/api/claims", {
        "claim_id": claim_id,
        "po_number": po_number,
        "vendor_id": vendor_id,
        "vendor_name": vendor_name,
        "damage_severity": damage_severity,
        "damage_types": damage_types,
        "affected_skus": affected_skus,
        "total_claim_value": total_claim_value,
        "alert_level": alert_level,
        "status": status,
        "recommended_action": recommended_action,
        "claim_narrative": claim_narrative,
    })


@mcp.tool()
def get_claim_by_id(claim_id: str) -> dict:
    """
    Retrieve a specific ERP claim by its claim_id.
    Returns full ERP claim record including erp_status (received | under_review | approved | rejected | paid),
    reviewer notes, and timestamps.
    """
    return _erp_get(f"/api/claims/{claim_id}")


@mcp.tool()
def list_erp_claims(
    vendor_id: Optional[str] = None,
    erp_status: Optional[str] = None,
) -> list[dict]:
    """
    List all ERP claims with optional filters.

    Args:
        vendor_id: Filter by vendor (e.g. 'vendor_acme'). Omit for all vendors.
        erp_status: Filter by ERP processing status: received | under_review | approved | rejected | paid
    """
    params: dict = {}
    if vendor_id:
        params["vendor_id"] = vendor_id
    if erp_status:
        params["status"] = erp_status
    return _erp_get("/api/claims", params=params or None)


@mcp.tool()
def update_claim_status(
    claim_id: str,
    new_status: str,
    reviewer_note: Optional[str] = None,
) -> dict:
    """
    Update the ERP processing status of a claim. Requires erp_admin or erp_manager role.

    Args:
        claim_id: The claim identifier to update
        new_status: New ERP status: approved | rejected | under_review | paid
        reviewer_note: Optional reviewer comment or justification
    """
    return _erp_patch(f"/api/claims/{claim_id}/status", {
        "status": new_status,
        "reviewer_note": reviewer_note,
    })


# ── SLA TOOLS ─────────────────────────────────────────────────────────────────

@mcp.tool()
def lookup_vendor_sla(
    vendor_id: str,
    damage_category: Optional[str] = None,
) -> dict:
    """
    Look up Service Level Agreement (SLA) policies for a freight vendor.
    Returns all SLA clauses or filters by damage category.

    Args:
        vendor_id: Vendor identifier — one of: vendor_acme | vendor_beta | vendor_gamma
        damage_category: Optional category filter (e.g. 'Electronics', 'Water Damage', 'Furniture')

    Returns vendor SLA with max_claim_value, claim_window_days, required_evidence, and exclusions.
    """
    policies = _load_sla()
    vendor = next((p for p in policies if p["vendor_id"] == vendor_id), None)
    if not vendor:
        return {"error": f"No SLA policy found for vendor_id={vendor_id}", "available_vendors": [p["vendor_id"] for p in policies]}

    clauses = vendor["policies"]
    if damage_category:
        matched = [c for c in clauses if damage_category.lower() in c["category"].lower() or damage_category.lower() in c["text"].lower()]
        clauses = matched or clauses  # fall back to all clauses if no match

    return {
        "vendor_id": vendor["vendor_id"],
        "vendor_name": vendor["vendor_name"],
        "contract_ref": vendor.get("contract_ref", ""),
        "clauses": clauses,
    }


@mcp.tool()
def search_sla_policies(
    query: str,
    vendor_id: Optional[str] = None,
) -> list[dict]:
    """
    Search SLA policy text by keyword across all vendors or a specific vendor.
    Useful for finding applicable clauses for a specific damage type.

    Args:
        query: Keyword or damage type to search (e.g. 'water damage', 'electronics', 'crush')
        vendor_id: Optional — restrict search to one vendor

    Returns list of matching SLA clauses with vendor info, claim limits, and evidence requirements.
    """
    policies = _load_sla()
    if vendor_id:
        policies = [p for p in policies if p["vendor_id"] == vendor_id]

    results = []
    q = query.lower()
    for vendor in policies:
        for clause in vendor["policies"]:
            if (q in clause["text"].lower() or
                    q in clause["category"].lower() or
                    q in clause["clause"].lower()):
                results.append({
                    "vendor_id": vendor["vendor_id"],
                    "vendor_name": vendor["vendor_name"],
                    "category": clause["category"],
                    "clause_ref": clause["clause"],
                    "policy_text": clause["text"],
                    "max_claim_value": clause["max_claim_value"],
                    "claim_window_days": clause["claim_window_days"],
                    "required_evidence": clause["required_evidence"],
                    "exclusions": clause.get("exclusions", ""),
                })
    return results


@mcp.tool()
def check_claim_eligibility(
    vendor_id: str,
    damage_category: str,
    claimed_value: float,
) -> dict:
    """
    Check whether a freight damage claim is eligible under the vendor's SLA and within value limits.

    Args:
        vendor_id: Vendor identifier (e.g. 'vendor_acme')
        damage_category: Damage type/category (e.g. 'Water Damage', 'Electronics', 'Physical Damage')
        claimed_value: Requested claim amount in USD

    Returns eligibility status, approved claim value (capped at SLA limit), required evidence list,
    and claim window in days.
    """
    policies = _load_sla()
    vendor = next((p for p in policies if p["vendor_id"] == vendor_id), None)
    if not vendor:
        return {"eligible": False, "reason": f"No SLA registered for vendor_id={vendor_id}"}

    # Find best matching clause
    best = None
    for clause in vendor["policies"]:
        if (damage_category.lower() in clause["category"].lower() or
                damage_category.lower() in clause["text"].lower()):
            if best is None or clause["max_claim_value"] > best["max_claim_value"]:
                best = clause
    if not best:
        best = vendor["policies"][0]  # fallback: general damage clause

    approved = min(claimed_value, best["max_claim_value"])
    eligible = claimed_value <= best["max_claim_value"]

    return {
        "eligible": eligible,
        "vendor_id": vendor_id,
        "vendor_name": vendor["vendor_name"],
        "matched_clause": best["clause"],
        "damage_category": best["category"],
        "claimed_value": claimed_value,
        "max_claim_value": best["max_claim_value"],
        "approved_value": approved,
        "claim_window_days": best["claim_window_days"],
        "required_evidence": best["required_evidence"],
        "exclusions": best.get("exclusions", ""),
        "verdict": (
            f"ELIGIBLE — ${approved:,.2f} approved (within SLA cap of ${best['max_claim_value']:,.2f})"
            if eligible else
            f"CAPPED — approved ${approved:,.2f} of claimed ${claimed_value:,.2f} (SLA cap: ${best['max_claim_value']:,.2f})"
        ),
    }


# ── INVENTORY TOOLS ───────────────────────────────────────────────────────────

@mcp.tool()
def get_inventory_by_sku(sku: str) -> dict:
    """
    Retrieve current inventory details for a specific SKU.
    Returns quantity_on_hand, unit_value, category, and fragile/hazmat flags.

    Args:
        sku: Stock Keeping Unit identifier (e.g. 'ELEC-001', 'APPL-002')
    """
    result = _erp_get(f"/api/inventory/{sku}")
    if result.get("erp_unavailable"):
        inventory = _load_local("inventory.json")
        match = next((i for i in inventory if i["sku"].upper() == sku.upper()), None)
        return match or {"error": f"SKU {sku} not found"}
    return result


@mcp.tool()
def search_inventory_by_name(query: str) -> list[dict]:
    """
    Search inventory items by name or keyword.
    Useful when SKUs are not known from the damage assessment.

    Args:
        query: Item name or keyword (e.g. 'laptop', 'refrigerator', 'monitor')
    """
    result = _erp_get("/api/inventory/search/by-name", params={"q": query})
    if isinstance(result, dict) and result.get("erp_unavailable"):
        inventory = _load_local("inventory.json")
        q = query.lower()
        return [i for i in inventory if q in i.get("name", "").lower()]
    return result


@mcp.tool()
def list_inventory(category: Optional[str] = None) -> list[dict]:
    """
    List all inventory items, optionally filtered by category.

    Args:
        category: Optional category filter: Electronics | Appliances | Furniture | Chemicals
    """
    params = {"category": category} if category else None
    result = _erp_get("/api/inventory", params=params)
    if isinstance(result, dict) and result.get("erp_unavailable"):
        inventory = _load_local("inventory.json")
        if category:
            return [i for i in inventory if i.get("category", "").lower() == category.lower()]
        return inventory
    return result


# ── PURCHASE ORDER TOOLS ──────────────────────────────────────────────────────

@mcp.tool()
def get_purchase_order(po_number: str) -> dict:
    """
    Retrieve full details for a purchase order including all line items, vendor info, and current status.

    Args:
        po_number: Purchase order number (e.g. 'PO-2024-0891')

    Returns PO with total_value, status (in_transit | delivered | disputed | cancelled),
    items list with SKU, name, quantity, and unit_price.
    """
    result = _erp_get(f"/api/purchase-orders/{po_number}")
    if isinstance(result, dict) and result.get("erp_unavailable"):
        pos = _load_local("purchase_orders.json")
        match = next((p for p in pos if p["po_number"] == po_number), None)
        return match or {"error": f"PO {po_number} not found"}
    return result


@mcp.tool()
def list_purchase_orders(
    vendor_id: Optional[str] = None,
    status: Optional[str] = None,
) -> list[dict]:
    """
    List purchase orders with optional vendor and status filters.

    Args:
        vendor_id: Filter by vendor (e.g. 'vendor_acme'). Omit for all vendors.
        status: Filter by status: in_transit | delivered | disputed | cancelled
    """
    params: dict = {}
    if vendor_id:
        params["vendor_id"] = vendor_id
    if status:
        params["status"] = status
    result = _erp_get("/api/purchase-orders", params=params or None)
    if isinstance(result, dict) and result.get("erp_unavailable"):
        pos = _load_local("purchase_orders.json")
        if vendor_id:
            pos = [p for p in pos if p.get("vendor_id") == vendor_id]
        if status:
            pos = [p for p in pos if p.get("status") == status]
        return pos
    return result


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    use_sse = "--sse" in sys.argv
    if use_sse:
        mcp.run(transport="sse")
    else:
        mcp.run(transport="stdio")
