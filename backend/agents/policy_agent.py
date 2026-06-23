"""
PolicyAgent: SLA policy lookup and claim eligibility check.

Primary path  : LLM calls ERP MCP tools (lookup_vendor_sla, check_claim_eligibility)
Fallback path : Qdrant RAG + direct LiteLLM completion (used when MCP unavailable)
"""
import json
from datetime import datetime, timezone

from backend.agents.state import AuditEntry, FreightState, PolicyMatch
from backend.core.llm import active_models, complete
from backend.rag.retriever import retrieve_policy_chunks

MCP_POLICY_PROMPT = """You are a freight claims policy analyst with access to ERP MCP tools.

Given the damage assessment below, do the following in order:
1. Call lookup_vendor_sla with the vendor_id to retrieve SLA clauses.
2. Call check_claim_eligibility with vendor_id, damage_category (from the damage types), \
and the estimated claim value.

After reviewing the tool results, return ONLY valid JSON matching this exact schema:
{
  "vendor_id": "vendor identifier string",
  "eligible_for_claim": true|false,
  "sla_clause": "most relevant clause text from the SLA",
  "max_claim_value": 0.00,
  "claim_window_days": 0,
  "required_evidence": ["list", "of", "required", "evidence"],
  "exclusion_applies": true|false,
  "exclusion_reason": "reason if exclusion applies, else null"
}

Return ONLY valid JSON. No markdown fences. No explanation."""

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

Base your answer strictly on the provided SLA excerpts. If a field is not found, use reasonable defaults.
Return ONLY valid JSON, no markdown fences, no explanation."""


def _parse_policy_json(raw: str, vendor_id: str | None) -> PolicyMatch:
    data = json.loads(raw)
    if not data.get("vendor_id"):
        data["vendor_id"] = vendor_id or "unknown"
    return PolicyMatch(**data)


def policy_agent(state: FreightState) -> dict:
    assessment = state.get("damage_assessment")
    if not assessment:
        return {"errors": state["errors"] + ["PolicyAgent: no damage_assessment in state"]}

    vendor_id = state.get("vendor_id")
    model_info = active_models()
    audit = AuditEntry(
        timestamp=datetime.now(timezone.utc).isoformat(),
        agent="PolicyAgent",
        model_used=f"{model_info['provider']}/{model_info['light']}",
    )

    # ── Primary: MCP tool-use loop ────────────────────────────────────────────
    try:
        from backend.mcp.erp_mcp import run_mcp_tool_loop  # lazy import — avoids subprocess on startup

        damage_category = assessment.damage_types[0] if assessment.damage_types else "Physical Damage"
        user_msg = (
            f"Damage Assessment:\n{assessment.model_dump_json(indent=2)}\n\n"
            f"Vendor ID: {vendor_id or 'unknown'}\n"
            f"Primary damage category: {damage_category}\n"
            f"Estimated claim value: 10000.00\n\n"
            "Look up the SLA policy and check claim eligibility, then return the policy JSON."
        )

        raw, input_tokens, output_tokens = run_mcp_tool_loop(
            messages=[{"role": "user", "content": user_msg}],
            model_alias="light",
            system_prompt=MCP_POLICY_PROMPT,
            max_tokens=1024,
        )
        audit.input_tokens = input_tokens
        audit.output_tokens = output_tokens
        audit.model_used = f"{model_info['provider']}/{model_info['light']} (mcp)"

        policy_match = _parse_policy_json(raw, vendor_id)
        return {
            "policy_match": policy_match,
            "audit_entries": state["audit_entries"] + [audit],
        }

    except Exception as mcp_exc:
        # ── Fallback: Qdrant RAG + direct completion ──────────────────────────
        audit.model_used = f"{model_info['provider']}/{model_info['light']} (rag-fallback)"

        query = f"{' '.join(assessment.damage_types)} {assessment.severity} damage"
        chunks = retrieve_policy_chunks(query, vendor_id, top_k=5)
        policy_context = "\n\n---\n\n".join(chunks) if chunks else "No SLA policy documents available."

        user_message = (
            f"Damage Assessment:\n{assessment.model_dump_json(indent=2)}\n\n"
            f"Vendor ID: {vendor_id or 'unknown'}\n\n"
            f"SLA Policy Excerpts:\n{policy_context}\n\n"
            "Return the policy eligibility JSON."
        )

        try:
            raw, input_tokens, output_tokens = complete(
                model_alias="light",
                system=POLICY_SYSTEM_PROMPT,
                user_message=user_message,
            )
            audit.input_tokens = input_tokens
            audit.output_tokens = output_tokens

            policy_match = _parse_policy_json(raw, vendor_id)
            return {
                "policy_match": policy_match,
                "audit_entries": state["audit_entries"] + [audit],
            }

        except Exception as exc:
            audit.error = f"MCP: {mcp_exc} | RAG: {exc}"
            return {
                "errors": state["errors"] + [f"PolicyAgent: {exc}"],
                "audit_entries": state["audit_entries"] + [audit],
            }
