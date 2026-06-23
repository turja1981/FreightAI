"""ERP Inventory API routes."""
import json
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from erp_service.auth import ERPTokenPayload, require_permission
from erp_service.config import erp_settings

router = APIRouter()


def _load_inventory() -> list[dict[str, Any]]:
    path = Path(erp_settings.data_dir) / "inventory.json"
    with open(path) as f:
        return json.load(f)


@router.get("/inventory")
async def list_inventory(
    category: Optional[str] = Query(None, description="Filter by category"),
    sku: Optional[str] = Query(None, description="Filter by SKU prefix"),
    _user: ERPTokenPayload = Depends(require_permission("read_inventory")),
) -> list[dict[str, Any]]:
    items = _load_inventory()
    if category:
        items = [i for i in items if i.get("category", "").lower() == category.lower()]
    if sku:
        items = [i for i in items if i["sku"].upper().startswith(sku.upper())]
    return items


@router.get("/inventory/{sku}")
async def get_inventory_item(
    sku: str,
    _user: ERPTokenPayload = Depends(require_permission("read_inventory")),
) -> dict[str, Any]:
    items = _load_inventory()
    match = next((i for i in items if i["sku"].upper() == sku.upper()), None)
    if not match:
        raise HTTPException(status_code=404, detail=f"SKU {sku} not found")
    return match


@router.get("/inventory/search/by-name")
async def search_inventory_by_name(
    q: str = Query(..., description="Keyword to search in item name"),
    _user: ERPTokenPayload = Depends(require_permission("read_inventory")),
) -> list[dict[str, Any]]:
    items = _load_inventory()
    keywords = q.lower().split()
    return [i for i in items if any(kw in i["name"].lower() for kw in keywords)]
