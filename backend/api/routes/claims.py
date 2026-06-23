"""GET /api/claims — retrieve stored claims."""
from fastapi import APIRouter, Depends, HTTPException

from backend.agents.state import ClaimOutput
from backend.api.auth import TokenPayload, require_role

router = APIRouter()

# In-memory store for hackathon; replace with DB in production
claims_store: dict[str, ClaimOutput] = {}


@router.get("/claims", response_model=list[ClaimOutput])
async def list_claims(
    _user: TokenPayload = Depends(require_role("admin", "warehouse_worker", "claims_auditor")),
) -> list[ClaimOutput]:
    return list(claims_store.values())


@router.get("/claims/{claim_id}", response_model=ClaimOutput)
async def get_claim(
    claim_id: str,
    _user: TokenPayload = Depends(require_role("admin", "warehouse_worker", "claims_auditor")),
) -> ClaimOutput:
    claim = claims_store.get(claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found")
    return claim
