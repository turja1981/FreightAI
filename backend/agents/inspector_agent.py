"""InspectorAgent: Multimodal damage analysis via LiteLLM (Sonnet/GPT-4o/Gemini/GenAI Lab Vision)."""
import json
from datetime import datetime, timezone

from backend.agents.state import AuditEntry, DamageAssessment, FreightState
from backend.core.llm import active_models, complete_multimodal
from backend.tools.audio_tool import transcribe_audio
from backend.tools.vision_tool import extract_frames, image_file_to_b64

INSPECTOR_SYSTEM_PROMPT = """You are a freight damage inspector AI. You will be given:
1. Video frames (images) from a warehouse inspection video
2. A voiceover transcript from the warehouse worker

Analyze ALL visual and audio evidence and return ONLY valid JSON matching this schema:
{
  "severity": "low|medium|high|critical",
  "damage_types": ["list of specific damage types observed"],
  "confidence": 0.0-1.0,
  "description": "concise description of damage observed",
  "affected_items": ["item names or SKUs visually identified"],
  "po_number_hint": "PO number if mentioned or visible, else null"
}

Severity definitions:
- low: cosmetic damage only, function unaffected
- medium: partial damage, some items unusable
- high: significant damage, majority of shipment affected
- critical: total loss or immediate supply chain risk

Return ONLY valid JSON, no markdown fences, no explanation."""


def inspector_agent(state: FreightState) -> dict:
    frames_b64: list[str] = []

    if state.get("video_path"):
        frames_b64 = extract_frames(state["video_path"], max_frames=5)

    if not frames_b64 and state.get("image_paths"):
        for path in state["image_paths"][:5]:
            frames_b64.append(image_file_to_b64(path))

    transcript = transcribe_audio(state.get("audio_path"))

    text_prompt = (
        f"Worker voiceover transcript:\n\"{transcript}\"\n\n"
        "Analyze all frames and the transcript. Return the damage assessment JSON."
    )

    model_info = active_models()
    audit = AuditEntry(
        timestamp=datetime.now(timezone.utc).isoformat(),
        agent="InspectorAgent",
        model_used=f"{model_info['provider']}/{model_info['heavy']}",
    )

    try:
        raw, input_tokens, output_tokens = complete_multimodal(
            model_alias="heavy",
            system=INSPECTOR_SYSTEM_PROMPT,
            frames_b64=frames_b64,
            text_prompt=text_prompt,
        )
        audit.input_tokens = input_tokens
        audit.output_tokens = output_tokens

        data = json.loads(raw)
        assessment = DamageAssessment(**data)

        return {
            "video_frames_b64": frames_b64,
            "audio_transcript": transcript,
            "damage_assessment": assessment,
            "audit_entries": state["audit_entries"] + [audit],
        }

    except Exception as exc:
        audit.error = str(exc)
        return {
            "video_frames_b64": frames_b64,
            "audio_transcript": transcript,
            "errors": state["errors"] + [f"InspectorAgent: {exc}"],
            "audit_entries": state["audit_entries"] + [audit],
        }
