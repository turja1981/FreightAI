"""PolicyAgent: RAG-based SLA policy lookup via LiteLLM (Haiku/GPT-4o-mini/Gemini Flash/GenAI Lab)."""
import json
from datetime import datetime, timezone

from backend.agents.state import AuditEntry, FreightState, PolicyMatch
from backend.core.llm import active_models, complete
from backend.rag.retriever import retrieve_policy_chunks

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
    assessment = state.get("damage_assessment")

    if not assessment:
        return {"errors": state["errors"] + ["PolicyAgent: no damage_assessment in state"]}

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

    model_info = active_models()
    audit = AuditEntry(
        timestamp=datetime.now(timezone.utc).isoformat(),
        agent="PolicyAgent",
        model_used=f"{model_info['provider']}/{model_info['light']}",
    )

    try:
        raw, input_tokens, output_tokens = complete(
            model_alias="light",
            system=POLICY_SYSTEM_PROMPT,
            user_message=user_message,
        )
        audit.input_tokens = input_tokens
        audit.output_tokens = output_tokens

        data = json.loads(raw)
        if not data.get("vendor_id"):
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
