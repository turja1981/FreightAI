"""Tests for GovernanceAgent — no LLM, fully deterministic."""
from backend.agents.governance_agent import governance_agent
from backend.agents.state import initial_state


def test_governance_scrubs_pii(sample_state, sample_claim_output):
    sample_state["claim_output"] = sample_claim_output
    sample_state["errors"] = []
    result = governance_agent(sample_state)

    assert result["pii_scrubbed"] is True
    assert result["compliance_passed"] is True
    assert len(result["audit_entries"]) == len(sample_state["audit_entries"]) + 1


def test_governance_fails_with_errors(sample_state, sample_claim_output):
    sample_state["claim_output"] = sample_claim_output
    sample_state["errors"] = ["InspectorAgent: timeout"]
    result = governance_agent(sample_state)

    assert result["pii_scrubbed"] is True
    assert result["compliance_passed"] is False


def test_governance_handles_missing_claim():
    state = initial_state(job_id="test-gov-001")
    state["claim_output"] = None
    result = governance_agent(state)

    assert result["compliance_passed"] is False


def test_pii_tool_scrubs_email():
    from backend.tools.pii_tool import scrub_pii
    text = "Contact: john.doe@example.com for details"
    scrubbed, found = scrub_pii(text)
    assert found is True
    assert "@" not in scrubbed
    assert "REDACTED_EMAIL" in scrubbed


def test_pii_tool_no_pii():
    from backend.tools.pii_tool import scrub_pii
    text = "Pallet arrived damaged. Crush marks on left side."
    scrubbed, found = scrub_pii(text)
    assert found is False
    assert scrubbed == text
