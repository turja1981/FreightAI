"""Shared pytest fixtures for FreightAI tests."""
import json
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from backend.agents.state import (
    AuditEntry,
    ClaimOutput,
    DamageAssessment,
    FreightState,
    InventoryImpact,
    PolicyMatch,
    initial_state,
)


@pytest.fixture
def sample_damage_assessment() -> DamageAssessment:
    return DamageAssessment(
        severity="high",
        damage_types=["water damage", "crush damage"],
        confidence=0.92,
        description="Pallet arrived severely water damaged. Three boxes of microchips appear crushed.",
        affected_items=["Microchip Set", "ELEC-003"],
        po_number_hint="PO-2024-0891",
    )


@pytest.fixture
def sample_policy_match() -> PolicyMatch:
    return PolicyMatch(
        vendor_id="vendor_acme",
        eligible_for_claim=True,
        sla_clause="Acme Logistics accepts liability for water damage and crush damage under Section 2.",
        max_claim_value=15000.0,
        claim_window_days=30,
        required_evidence=["photographs", "signed Bill of Lading", "damage report form DA-7"],
        exclusion_applies=False,
    )


@pytest.fixture
def sample_inventory_impact() -> InventoryImpact:
    return InventoryImpact(
        po_number="PO-2024-0891",
        vendor_id="vendor_acme",
        vendor_name="Acme Logistics Ltd",
        affected_skus=[
            {"sku": "ELEC-003", "name": "Microchip Set", "quantity_affected": 5, "unit_value": 450.0}
        ],
        total_po_value=19200.0,
        estimated_loss_value=2250.0,
        stock_impact="Medium — buffer stock may last 2 weeks before production impact",
        manufacturing_halt_risk=True,
    )


@pytest.fixture
def sample_claim_output(
    sample_damage_assessment, sample_policy_match, sample_inventory_impact
) -> ClaimOutput:
    return ClaimOutput(
        claim_id="CLM-ABCD1234",
        status="escalated",
        alert_level="critical",
        recommended_action="Escalate to procurement. Notify Acme Logistics and file claim DA-7 within 30 days.",
        damage_assessment=sample_damage_assessment,
        policy_match=sample_policy_match,
        inventory_impact=sample_inventory_impact,
        total_claim_value=2250.0,
        claim_narrative=(
            "Critical water and crush damage detected on PO-2024-0891 from Acme Logistics. "
            "5 units of microchip sets are affected ($2,250 estimated loss). "
            "Manufacturing halt risk is high; immediate escalation recommended."
        ),
    )


@pytest.fixture
def sample_state(
    sample_damage_assessment, sample_policy_match, sample_inventory_impact, sample_claim_output
) -> FreightState:
    state = initial_state(
        job_id="test-job-001",
        vendor_id="vendor_acme",
        image_paths=[],
    )
    state["damage_assessment"] = sample_damage_assessment
    state["policy_match"] = sample_policy_match
    state["inventory_impact"] = sample_inventory_impact
    state["claim_output"] = sample_claim_output
    state["audio_transcript"] = "Pallet arrived wet. Three boxes of microchips are ruined. PO is 5543."
    return state


@pytest.fixture
def mock_anthropic_response():
    """Factory that returns a mock Anthropic messages.create response."""
    def _make(text: str):
        mock = MagicMock()
        mock.content = [MagicMock(text=text)]
        mock.usage = MagicMock(input_tokens=100, output_tokens=200)
        return mock
    return _make


@pytest.fixture
def temp_video_path(tmp_path: Path) -> str:
    """Create a minimal 2-frame video file using OpenCV."""
    try:
        import cv2
        video_path = str(tmp_path / "test_video.mp4")
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(video_path, fourcc, 1, (320, 240))
        for _ in range(2):
            frame = np.zeros((240, 320, 3), dtype=np.uint8)
            frame[:, :] = (50, 100, 150)
            writer.write(frame)
        writer.release()
        return video_path
    except Exception:
        return ""
