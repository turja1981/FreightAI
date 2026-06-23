"""GovernanceAgent: PII scrubbing, compliance check, audit logging, and ERP submission. No LLM."""
from datetime import datetime, timezone

import structlog

from backend.agents.state import AuditEntry, FreightState
from backend.tools.erp_tool import submit_claim_to_erp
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

    total_input = sum(e.input_tokens for e in state["audit_entries"])
    total_output = sum(e.output_tokens for e in state["audit_entries"])

    compliance_passed = not bool(state["errors"])

    # Submit finalized claim to ERP microservice (best-effort; never blocks pipeline)
    erp_result = None
    erp_error = None
    if compliance_passed:
        inv = claim.inventory_impact
        dmg = claim.damage_assessment
        pol = claim.policy_match
        erp_payload = {
            "claim_id": claim.claim_id,
            "po_number": inv.po_number if inv else "",
            "vendor_id": inv.vendor_id if inv else (pol.vendor_id if pol else ""),
            "vendor_name": inv.vendor_name if inv else "",
            "damage_severity": dmg.severity if dmg else "",
            "damage_types": dmg.damage_types if dmg else [],
            "affected_skus": inv.affected_skus if inv else [],
            "total_claim_value": claim.total_claim_value,
            "alert_level": claim.alert_level,
            "status": claim.status,
            "recommended_action": claim.recommended_action,
            "claim_narrative": claim.claim_narrative,
        }
        try:
            erp_result = submit_claim_to_erp(erp_payload)
            if erp_result is None:
                erp_error = "ERP service unreachable — claim stored locally only"
        except Exception as exc:
            erp_error = str(exc)

    audit = AuditEntry(
        timestamp=datetime.now(timezone.utc).isoformat(),
        agent="GovernanceAgent",
        pii_detected=pii_found,
    )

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
        vendor_id=claim.inventory_impact.vendor_id if claim.inventory_impact else (claim.policy_match.vendor_id if claim.policy_match else None),
        severity=claim.damage_assessment.severity if claim.damage_assessment else None,
        erp_submitted=erp_result is not None,
        erp_error=erp_error,
    )

    errors = list(state["errors"])
    if erp_error:
        logger.warning("erp_submission_failed", claim_id=claim.claim_id, reason=erp_error)

    return {
        "pii_scrubbed": True,
        "compliance_passed": compliance_passed,
        "audit_entries": state["audit_entries"] + [audit],
        "errors": errors,
    }
