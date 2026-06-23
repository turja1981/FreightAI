"""LangGraph state definitions for the FreightAI agent pipeline."""
from typing import Any, Optional, TypedDict

from pydantic import BaseModel, Field


class DamageAssessment(BaseModel):
    severity: str = Field(description="low | medium | high | critical")
    damage_types: list[str] = Field(description="e.g. ['crush damage', 'water damage']")
    confidence: float = Field(ge=0.0, le=1.0)
    description: str = Field(description="Human-readable damage description")
    affected_items: list[str] = Field(description="Item names or SKUs visually identified")
    po_number_hint: Optional[str] = Field(None, description="PO number if visible/spoken")


class PolicyMatch(BaseModel):
    vendor_id: str
    eligible_for_claim: bool
    sla_clause: str = Field(description="Relevant SLA clause text excerpt")
    max_claim_value: float
    claim_window_days: int
    required_evidence: list[str]
    exclusion_applies: bool
    exclusion_reason: Optional[str] = None


class InventoryImpact(BaseModel):
    po_number: str
    vendor_id: str
    vendor_name: str
    affected_skus: list[dict[str, Any]]
    total_po_value: float
    estimated_loss_value: float
    stock_impact: str = Field(description="e.g. 'Low — buffer stock available'")
    manufacturing_halt_risk: bool


class ClaimOutput(BaseModel):
    claim_id: str
    status: str = Field(description="draft | submitted | escalated | rejected")
    alert_level: str = Field(description="info | warning | critical")
    recommended_action: str
    damage_assessment: DamageAssessment
    policy_match: PolicyMatch
    inventory_impact: InventoryImpact
    total_claim_value: float
    claim_narrative: str = Field(description="Business-readable summary for ops team")


class AuditEntry(BaseModel):
    timestamp: str
    agent: str
    model_used: Optional[str] = None
    input_tokens: int = 0
    output_tokens: int = 0
    pii_detected: bool = False
    error: Optional[str] = None


class FreightState(TypedDict):
    # Inputs
    job_id: str
    video_path: Optional[str]
    audio_path: Optional[str]
    image_paths: list[str]
    vendor_id: Optional[str]

    # Derived by InspectorAgent
    video_frames_b64: list[str]
    audio_transcript: str

    # Agent outputs (each agent sets its own field)
    damage_assessment: Optional[DamageAssessment]
    policy_match: Optional[PolicyMatch]
    inventory_impact: Optional[InventoryImpact]
    claim_output: Optional[ClaimOutput]

    # Governance
    pii_scrubbed: bool
    compliance_passed: bool

    # Observability
    audit_entries: list[AuditEntry]
    errors: list[str]


def initial_state(
    job_id: str,
    vendor_id: Optional[str] = None,
    video_path: Optional[str] = None,
    audio_path: Optional[str] = None,
    image_paths: Optional[list[str]] = None,
) -> FreightState:
    return FreightState(
        job_id=job_id,
        video_path=video_path,
        audio_path=audio_path,
        image_paths=image_paths or [],
        vendor_id=vendor_id,
        video_frames_b64=[],
        audio_transcript="",
        damage_assessment=None,
        policy_match=None,
        inventory_impact=None,
        claim_output=None,
        pii_scrubbed=False,
        compliance_passed=False,
        audit_entries=[],
        errors=[],
    )
