"""ERP Purchase Orders API routes."""
import json
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from erp_service.auth import ERPTokenPayload, require_permission
from erp_service.config import erp_settings

router = APIRouter()


def _load_pos() -> list[dict[str, Any]]:
    path = Path(erp_settings.data_dir) / "purchase_orders.json"
    with open(path) as f:
        return json.load(f)


class POStatusUpdate(BaseModel):
    status: str  # in_transit | delivered | disputed | cancelled


@router.get("/purchase-orders")
async def list_purchase_orders(
    vendor_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    _user: ERPTokenPayload = Depends(require_permission("read_po")),
) -> list[dict[str, Any]]:
    pos = _load_pos()
    if vendor_id:
        pos = [p for p in pos if p.get("vendor_id") == vendor_id]
    if status:
        pos = [p for p in pos if p.get("status") == status]
    return pos


@router.get("/purchase-orders/{po_number}")
async def get_purchase_order(
    po_number: str,
    _user: ERPTokenPayload = Depends(require_permission("read_po")),
) -> dict[str, Any]:
    pos = _load_pos()
    match = next((p for p in pos if p["po_number"] == po_number), None)
    if not match:
        raise HTTPException(status_code=404, detail=f"PO {po_number} not found")
    return match


@router.patch("/purchase-orders/{po_number}/status")
async def update_po_status(
    po_number: str,
    update: POStatusUpdate,
    _user: ERPTokenPayload = Depends(require_permission("write_po")),
) -> dict[str, Any]:
    """Update PO status — erp_admin and erp_manager only."""
    pos = _load_pos()
    match = next((p for p in pos if p["po_number"] == po_number), None)
    if not match:
        raise HTTPException(status_code=404, detail=f"PO {po_number} not found")
    # In production: persist to DB. For demo: return updated object.
    updated = {**match, "status": update.status}
    return updated
