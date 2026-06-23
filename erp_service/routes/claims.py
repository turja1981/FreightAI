"""ERP Claims API routes — submitted by FreightAI service account."""
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from erp_service.auth import ERPTokenPayload, require_permission

router = APIRouter()

# In-memory claims store (production: persistent DB)
_erp_claims_store: dict[str, dict[str, Any]] = {}


class ERPClaimSubmission(BaseModel):
    claim_id: str
    po_number: str
    vendor_id: str
    vendor_name: str
    damage_severity: str
    damage_types: list[str]
    affected_skus: list[dict[str, Any]]
    total_claim_value: float
    alert_level: str
    status: str
    recommended_action: str
    claim_narrative: str
    submitted_by: Optional[str] = "freightai-service"


class ERPClaimStatusUpdate(BaseModel):
    status: str  # approved | rejected | under_review | paid
    reviewer_note: Optional[str] = None


@router.post("/claims", status_code=201)
async def submit_claim(
    claim: ERPClaimSubmission,
    user: ERPTokenPayload = Depends(require_permission("write_claims")),
) -> dict[str, Any]:
    """Submit a new freight damage claim from FreightAI agent pipeline."""
    if claim.claim_id in _erp_claims_store:
        raise HTTPException(status_code=409, detail=f"Claim {claim.claim_id} already exists")

    record = {
        **claim.model_dump(),
        "erp_received_at": datetime.now(timezone.utc).isoformat(),
        "erp_status": "received",
        "received_by": user.sub,
    }
    _erp_claims_store[claim.claim_id] = record
    return record


@router.get("/claims")
async def list_erp_claims(
    vendor_id: Optional[str] = None,
    status: Optional[str] = None,
    _user: ERPTokenPayload = Depends(require_permission("read_claims")),
) -> list[dict[str, Any]]:
    claims = list(_erp_claims_store.values())
    if vendor_id:
        claims = [c for c in claims if c.get("vendor_id") == vendor_id]
    if status:
        claims = [c for c in claims if c.get("erp_status") == status]
    return claims


@router.get("/claims/{claim_id}")
async def get_erp_claim(
    claim_id: str,
    _user: ERPTokenPayload = Depends(require_permission("read_claims")),
) -> dict[str, Any]:
    claim = _erp_claims_store.get(claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found in ERP")
    return claim


@router.patch("/claims/{claim_id}/status")
async def update_erp_claim_status(
    claim_id: str,
    update: ERPClaimStatusUpdate,
    user: ERPTokenPayload = Depends(require_permission("write_claims")),
) -> dict[str, Any]:
    """Update claim ERP status — erp_admin and erp_manager only."""
    claim = _erp_claims_store.get(claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found in ERP")
    claim["erp_status"] = update.status
    claim["reviewer_note"] = update.reviewer_note
    claim["reviewed_by"] = user.sub
    claim["reviewed_at"] = datetime.now(timezone.utc).isoformat()
    return claim
