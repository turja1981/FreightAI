"""Tests for InspectorAgent — patches litellm.completion."""
import json
from unittest.mock import MagicMock, patch

from backend.agents.inspector_agent import inspector_agent
from backend.agents.state import initial_state


def _mock_litellm(text: str):
    """Return a mock litellm ModelResponse for the given text."""
    response = MagicMock()
    response.choices = [MagicMock()]
    response.choices[0].message.content = text
    response.usage = MagicMock(prompt_tokens=100, completion_tokens=200)
    return response


def test_inspector_agent_with_mock_llm():
    damage_json = json.dumps({
        "severity": "high",
        "damage_types": ["water damage", "crush damage"],
        "confidence": 0.9,
        "description": "Pallet arrived wet with crush marks",
        "affected_items": ["Microchip Set"],
        "po_number_hint": "PO-2024-0891",
    })
    state = initial_state(job_id="test-001", vendor_id="vendor_acme")

    with patch("backend.core.llm.litellm.completion", return_value=_mock_litellm(damage_json)):
        result = inspector_agent(state)

    assert "damage_assessment" in result
    assert result["damage_assessment"].severity == "high"
    assert "water damage" in result["damage_assessment"].damage_types
    assert len(result["audit_entries"]) == 1
    assert result["audit_entries"][0].agent == "InspectorAgent"


def test_inspector_agent_handles_llm_error():
    state = initial_state(job_id="test-002")

    with patch("backend.core.llm.litellm.completion", side_effect=Exception("API timeout")):
        result = inspector_agent(state)

    assert "errors" in result
    assert any("InspectorAgent" in e for e in result["errors"])


def test_inspector_handles_no_media():
    """Should still run (with mock transcript) even without video or images."""
    state = initial_state(job_id="test-003", vendor_id="vendor_acme")
    damage_json = json.dumps({
        "severity": "low",
        "damage_types": ["torn label"],
        "confidence": 0.5,
        "description": "Minor label damage",
        "affected_items": [],
        "po_number_hint": None,
    })

    with patch("backend.core.llm.litellm.completion", return_value=_mock_litellm(damage_json)):
        result = inspector_agent(state)

    assert result.get("damage_assessment") is not None
    assert result["damage_assessment"].severity == "low"
