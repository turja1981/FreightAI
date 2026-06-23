"""PolicyAgent: RAG-based SLA policy lookup using Claude Haiku (fast, text-only)."""
import json
from datetime import datetime, timezone

import anthropic

from backend.agents.state import AuditEntry, FreightState, PolicyMatch
from backend.config import settings
from backend.rag.retriever import retrieve_policy_chunks

HAIKU = "claude-haiku-4-5-20251001"

POLICY_SYSTEM_PROMPT = """You are a freight claims policy analyst. You will be given:
1. Damage assessment data (JSON)
2. Relevant SLA policy excerpts retrieved from the vendor's contract

Determine claim eligibility and return ONLY valid JSON matching this schema:
{
  "vendor_id": "vendor identifier string",
  "eligible_for_claim": true|false,
  "sla_clause": "most relevant clause text quoted from the SLA",
  "max_claim_value": 0.00,
  "claim_window_days": 0,
  "required_evidence": ["list of required evidence items"],
  "exclusion_applies": true|false,
  "exclusion_reason": "reason if exclusion applies, else null"
}

Base your answer strictly on the provided SLA excerpts. If a field is not found in the excerpts, use reasonable defaults.
Return ONLY valid JSON, no markdown fences, no explanation."""


def policy_agent(state: FreightState) -> dict:
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    assessment = state.get("damage_assessment")

    if not assessment:
        return {
            "errors": state["errors"] + ["PolicyAgent: no damage_assessment in state"],
        }

    vendor_id = state.get("vendor_id")
    query = f"{' '.join(assessment.damage_types)} {assessment.severity} damage"

    chunks = retrieve_policy_chunks(query, vendor_id, top_k=5)
    policy_context = "\n\n---\n\n".join(chunks) if chunks else "No SLA policy documents available."

    user_message = (
        f"Damage Assessment:\n{assessment.model_dump_json(indent=2)}\n\n"
        f"Vendor ID: {vendor_id or 'unknown'}\n\n"
        f"SLA Policy Excerpts:\n{policy_context}\n\n"
        "Return the policy eligibility JSON."
    )

    audit = AuditEntry(
        timestamp=datetime.now(timezone.utc).isoformat(),
        agent="PolicyAgent",
        model_used=HAIKU,
    )

    try:
        response = client.messages.create(
            model=HAIKU,
            max_tokens=1024,
            system=POLICY_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        raw = response.content[0].text.strip()
        audit.input_tokens = response.usage.input_tokens
        audit.output_tokens = response.usage.output_tokens

        data = json.loads(raw)
        if "vendor_id" not in data or not data["vendor_id"]:
            data["vendor_id"] = vendor_id or "unknown"

        policy_match = PolicyMatch(**data)
        return {
            "policy_match": policy_match,
            "audit_entries": state["audit_entries"] + [audit],
        }

    except Exception as exc:
        audit.error = str(exc)
        return {
            "errors": state["errors"] + [f"PolicyAgent: {exc}"],
            "audit_entries": state["audit_entries"] + [audit],
        }
