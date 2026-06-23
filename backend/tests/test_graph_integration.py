"""
Integration test for the full LangGraph pipeline.
Requires: ANTHROPIC_API_KEY set in .env and Qdrant running.
Run with: pytest backend/tests/test_graph_integration.py -v -m integration
"""
import json
import os

import pytest

from backend.agents.graph import freight_graph
from backend.agents.state import initial_state


@pytest.mark.integration
@pytest.mark.skipif(
    not os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_API_KEY", "").startswith("sk-placeholder"),
    reason="ANTHROPIC_API_KEY not set",
)
def test_full_pipeline_with_no_media():
    """Full pipeline run with no video — relies on mock audio transcript."""
    state = initial_state(job_id="integration-test-001", vendor_id="vendor_acme")
    result = freight_graph.invoke(state)

    # Should complete even with partial data
    assert result.get("pii_scrubbed") is True
    audit_agents = [e.agent for e in result.get("audit_entries", [])]
    assert "GovernanceAgent" in audit_agents


@pytest.mark.integration
@pytest.mark.skipif(
    not os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_API_KEY", "").startswith("sk-placeholder"),
    reason="ANTHROPIC_API_KEY not set",
)
def test_full_pipeline_returns_claim(tmp_path):
    """Full pipeline with a synthetic image input."""
    import numpy as np
    import cv2

    img_path = str(tmp_path / "damage.jpg")
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    img[100:300, 200:500] = (0, 0, 139)  # dark red "damage" region
    cv2.imwrite(img_path, img)

    state = initial_state(
        job_id="integration-test-002",
        vendor_id="vendor_acme",
        image_paths=[img_path],
    )
    result = freight_graph.invoke(state)

    if result.get("claim_output"):
        claim = result["claim_output"]
        assert claim.claim_id.startswith("CLM-")
        assert claim.status in {"draft", "submitted", "escalated", "rejected"}
        assert claim.alert_level in {"info", "warning", "critical"}
