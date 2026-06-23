"""ClaimAgent: Synthesizes all agent outputs into a structured claim using Claude Sonnet."""
import json
import uuid
from datetime import datetime, timezone

import anthropic

from backend.agents.state import AuditEntry, ClaimOutput, FreightState
from backend.config import settings

SONNET = "claude-sonnet-4-6"

CLAIM_SYSTEM_PROMPT = """You are a freight claims manager AI. You will be given:
1. Damage assessment (what was damaged, severity)
2. Policy match (whether the claim is eligible, max value)
3. Inventory impact (financial and operational impact)

Generate a structured freight claim. Return ONLY valid JSON matching this schema:
{
  "status": "draft|submitted|escalated|rejected",
  "alert_level": "info|warning|critical",
  "recommended_action": "clear, actionable instruction for the ops team",
  "total_claim_value": 0.00,
  "claim_narrative": "2-3 sentence business-readable summary of the claim"
}

Guidelines:
- status = "rejected" only if policy_match.eligible_for_claim is false
- status = "escalated" if severity is critical or total_claim_value > 10000
- status = "submitted" otherwise
- alert_level = "critical" if manufacturing_halt_risk is true or severity is critical
- alert_level = "warning" if severity is high
- alert_level = "info" otherwise
- total_claim_value = min(estimated_loss_value, max_claim_value)
- recommended_action must be specific and actionable

Return ONLY valid JSON, no markdown fences, no explanation."""


def claim_agent(state: FreightState) -> dict:
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    assessment = state.get("damage_assessment")
    policy = state.get("policy_match")
    inventory = state.get("inventory_impact")

    if not all([assessment, policy, inventory]):
        missing = [k for k, v in [("damage", assessment), ("policy", policy), ("inventory", inventory)] if not v]
        return {
            "errors": state["errors"] + [f"ClaimAgent: missing {missing}"],
        }

    user_message = (
        f"Damage Assessment:\n{assessment.model_dump_json(indent=2)}\n\n"
        f"Policy Match:\n{policy.model_dump_json(indent=2)}\n\n"
        f"Inventory Impact:\n{inventory.model_dump_json(indent=2)}\n\n"
        "Generate the claim summary JSON."
    )

    audit = AuditEntry(
        timestamp=datetime.now(timezone.utc).isoformat(),
        agent="ClaimAgent",
        model_used=SONNET,
    )

    try:
        response = client.messages.create(
            model=SONNET,
            max_tokens=1024,
            system=CLAIM_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        raw = response.content[0].text.strip()
        audit.input_tokens = response.usage.input_tokens
        audit.output_tokens = response.usage.output_tokens

        data = json.loads(raw)
        claim_id = f"CLM-{uuid.uuid4().hex[:8].upper()}"

        claim = ClaimOutput(
            claim_id=claim_id,
            damage_assessment=assessment,
            policy_match=policy,
            inventory_impact=inventory,
            **data,
        )
        return {
            "claim_output": claim,
            "audit_entries": state["audit_entries"] + [audit],
        }

    except Exception as exc:
        audit.error = str(exc)
        return {
            "errors": state["errors"] + [f"ClaimAgent: {exc}"],
            "audit_entries": state["audit_entries"] + [audit],
        }
