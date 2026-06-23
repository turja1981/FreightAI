"""
GovernanceAgent: PII scrubbing, compliance check, audit logging, and ERP claim submission.
No LLM — fully deterministic.

ERP submission strategy:
  1. Try MCP call_mcp_tool("submit_freight_claim", ...) — uses ERP MCP server
  2. Fallback: direct HTTP via submit_claim_to_erp()
  Pipeline NEVER blocks on ERP failure — errors are logged as warnings only.
"""
import json
from datetime import datetime, timezone

import structlog

from backend.agents.state import AuditEntry, FreightState
from backend.tools.erp_tool import submit_claim_to_erp
from backend.tools.pii_tool import detect_pii, scrub_pii

logger = structlog.get_logger("freightai.audit")


def _build_erp_payload(claim) -> dict:
    inv = claim.inventory_impact
    dmg = claim.damage_assessment
    pol = claim.policy_match
    return {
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


def _submit_to_erp(payload: dict) -> tuple[bool, str | None]:
    """
    Best-effort ERP submission: MCP first, HTTP fallback.
    Returns (submitted: bool, error: str | None).
    """
    # Try MCP submission
    try:
        from backend.mcp.erp_mcp import call_mcp_tool  # lazy import

        result_text = call_mcp_tool("submit_freight_claim", payload)
        if result_text:
            return True, None
    except Exception as mcp_exc:
        pass  # fall through to HTTP

    # HTTP fallback
    try:
        result = submit_claim_to_erp(payload)
        if result is not None:
            return True, None
        return False, "ERP HTTP service unreachable — claim stored locally only"
    except Exception as http_exc:
        return False, str(http_exc)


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

    erp_submitted = False
    erp_error = None
    if compliance_passed:
        payload = _build_erp_payload(claim)
        erp_submitted, erp_error = _submit_to_erp(payload)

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
        vendor_id=(
            claim.inventory_impact.vendor_id if claim.inventory_impact
            else (claim.policy_match.vendor_id if claim.policy_match else None)
        ),
        severity=claim.damage_assessment.severity if claim.damage_assessment else None,
        erp_submitted=erp_submitted,
        erp_error=erp_error,
    )

    if erp_error:
        logger.warning("erp_submission_failed", claim_id=claim.claim_id, reason=erp_error)

    return {
        "pii_scrubbed": True,
        "compliance_passed": compliance_passed,
        "audit_entries": state["audit_entries"] + [audit],
        "errors": list(state["errors"]),
    }
