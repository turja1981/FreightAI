"""POST /api/process — invoke the LangGraph pipeline and return a claim."""
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.agents.graph import freight_graph
from backend.agents.state import initial_state
from backend.api.auth import TokenPayload, require_role
from backend.api.routes.claims import claims_store

router = APIRouter()


class ProcessRequest(BaseModel):
    job_id: str
    vendor_id: Optional[str] = None
    video_path: Optional[str] = None
    audio_path: Optional[str] = None
    image_paths: list[str] = []


class ProcessResponse(BaseModel):
    job_id: str
    claim_id: Optional[str]
    status: Optional[str]
    alert_level: Optional[str]
    total_claim_value: Optional[float]
    compliance_passed: bool
    errors: list[str]


@router.post("/process", response_model=ProcessResponse)
async def process_freight(
    req: ProcessRequest,
    _user: TokenPayload = Depends(require_role("admin", "warehouse_worker")),
) -> ProcessResponse:
    # Validate file paths exist
    for path in [req.video_path, req.audio_path] + req.image_paths:
        if path and not Path(path).exists():
            raise HTTPException(status_code=400, detail=f"File not found: {path}")

    state = initial_state(
        job_id=req.job_id,
        vendor_id=req.vendor_id,
        video_path=req.video_path,
        audio_path=req.audio_path,
        image_paths=req.image_paths,
    )

    result = freight_graph.invoke(state)

    claim = result.get("claim_output")
    if claim:
        claims_store[claim.claim_id] = claim

    return ProcessResponse(
        job_id=req.job_id,
        claim_id=claim.claim_id if claim else None,
        status=claim.status if claim else None,
        alert_level=claim.alert_level if claim else None,
        total_claim_value=claim.total_claim_value if claim else None,
        compliance_passed=result.get("compliance_passed", False),
        errors=result.get("errors", []),
    )
