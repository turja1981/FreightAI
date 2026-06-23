"""Tests for InspectorAgent."""
import json
from unittest.mock import MagicMock, patch

from backend.agents.inspector_agent import inspector_agent
from backend.agents.state import initial_state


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

    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=damage_json)]
    mock_response.usage = MagicMock(input_tokens=100, output_tokens=200)

    with patch("backend.agents.inspector_agent.anthropic.Anthropic") as MockClient:
        MockClient.return_value.messages.create.return_value = mock_response
        result = inspector_agent(state)

    assert "damage_assessment" in result
    assert result["damage_assessment"].severity == "high"
    assert "water damage" in result["damage_assessment"].damage_types
    assert len(result["audit_entries"]) == 1
    assert result["audit_entries"][0].agent == "InspectorAgent"


def test_inspector_agent_handles_llm_error():
    state = initial_state(job_id="test-002")

    with patch("backend.agents.inspector_agent.anthropic.Anthropic") as MockClient:
        MockClient.return_value.messages.create.side_effect = Exception("API timeout")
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

    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=damage_json)]
    mock_response.usage = MagicMock(input_tokens=50, output_tokens=100)

    with patch("backend.agents.inspector_agent.anthropic.Anthropic") as MockClient:
        MockClient.return_value.messages.create.return_value = mock_response
        result = inspector_agent(state)

    assert result.get("damage_assessment") is not None
    assert result["damage_assessment"].severity == "low"
