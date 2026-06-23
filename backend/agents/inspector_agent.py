"""InspectorAgent: Multimodal damage analysis using Claude claude-sonnet-4-6 vision."""
import json
from datetime import datetime, timezone

import anthropic

from backend.agents.state import AuditEntry, DamageAssessment, FreightState
from backend.config import settings
from backend.tools.audio_tool import transcribe_audio
from backend.tools.vision_tool import extract_frames, image_file_to_b64

SONNET = "claude-sonnet-4-6"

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
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    frames_b64: list[str] = []

    # Extract video frames
    if state.get("video_path"):
        frames_b64 = extract_frames(state["video_path"], max_frames=5)

    # Fall back to still images
    if not frames_b64 and state.get("image_paths"):
        for path in state["image_paths"][:5]:
            frames_b64.append(image_file_to_b64(path))

    # Transcribe audio
    transcript = transcribe_audio(state.get("audio_path"))

    # Build multimodal message content
    content: list[dict] = []
    for b64 in frames_b64:
        content.append({
            "type": "image",
            "source": {"type": "base64", "media_type": "image/jpeg", "data": b64},
        })

    content.append({
        "type": "text",
        "text": (
            f"Worker voiceover transcript:\n\"{transcript}\"\n\n"
            "Analyze all frames and the transcript. Return the damage assessment JSON."
        ),
    })

    audit = AuditEntry(
        timestamp=datetime.now(timezone.utc).isoformat(),
        agent="InspectorAgent",
        model_used=SONNET,
    )

    try:
        response = client.messages.create(
            model=SONNET,
            max_tokens=1024,
            system=INSPECTOR_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": content}],
        )
        raw = response.content[0].text.strip()
        audit.input_tokens = response.usage.input_tokens
        audit.output_tokens = response.usage.output_tokens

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
