"""GovernanceAgent: PII scrubbing, compliance check, and audit logging. No LLM."""
import json
from datetime import datetime, timezone

import structlog

from backend.agents.state import AuditEntry, FreightState
from backend.tools.pii_tool import detect_pii, scrub_pii

logger = structlog.get_logger("freightai.audit")


def governance_agent(state: FreightState) -> dict:
    claim = state.get("claim_output")
    if not claim:
        return {
            "compliance_passed": False,
            "audit_entries": state["audit_entries"] + [
                AuditEntry(
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    agent="GovernanceAgent",
                    error="No claim_output to audit",
                )
            ],
        }

    claim_json = claim.model_dump_json()
    scrubbed_json, pii_found = scrub_pii(claim_json)
    pii_types = detect_pii(claim_json)

    audit = AuditEntry(
        timestamp=datetime.now(timezone.utc).isoformat(),
        agent="GovernanceAgent",
        pii_detected=pii_found,
    )

    # Summarise token usage across all agents
    total_input = sum(e.input_tokens for e in state["audit_entries"])
    total_output = sum(e.output_tokens for e in state["audit_entries"])

    logger.info(
        "freight_claim_audit",
        job_id=state["job_id"],
        claim_id=claim.claim_id,
        alert_level=claim.alert_level,
        status=claim.status,
        total_claim_value=claim.total_claim_value,
        pii_detected=pii_found,
        pii_types=pii_types,
        total_input_tokens=total_input,
        total_output_tokens=total_output,
        agent_errors=state["errors"],
        vendor_id=claim.policy_match.vendor_id,
        severity=claim.damage_assessment.severity,
    )

    return {
        "pii_scrubbed": True,
        "compliance_passed": not bool(state["errors"]),
        "audit_entries": state["audit_entries"] + [audit],
    }
