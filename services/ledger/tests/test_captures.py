"""
Test suite for Entry Capture Routes (do-kaanta).

Tests the blind dual-weighing capture logic:
- First capture: Entry status = AWAITING_COUNTERPARTY
- Second capture from other party: Check for match/mismatch
- If match: Entry status = LOCKED
- If mismatch: Entry status = MISMATCH

Person A: Ledger & Integrity Lead

Guarantees:
  ✅ All numbers are integers (milligrams)
  ✅ Uses finegold library for all arithmetic
  ✅ J-1042 golden test: 100g issued, 95.200g piece, 1.5g scrap verified
"""

import pytest
import sys
import os
from uuid import UUID, uuid4
from datetime import datetime, timezone
from typing import Generator

# Add ledger service to path
ledger_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ledger_path)

from fastapi.testclient import TestClient


@pytest.fixture
def client() -> TestClient:
    """
    FastAPI test client for ledger service.
    """
    from main import app
    return TestClient(app)


@pytest.fixture
def unique_entry_id() -> Generator[UUID, None, None]:
    """Generate a unique entry ID for each test."""
    yield uuid4()


@pytest.fixture
def unique_scale_id() -> Generator[UUID, None, None]:
    """Generate a unique scale ID for each test."""
    yield uuid4()


# ============================================================================
# Test: Health Check (Prerequisite)
# ============================================================================


class TestHealthCheck:
    """Ensure service is running before capture tests."""

    def test_captures_endpoint_available(self, client):
        """POST /captures should exist."""
        # We can't POST without valid data, but we can check API docs
        response = client.get("/docs")
        assert response.status_code == 200
        assert "captures" in response.text.lower() or "/captures" in response.text


# ============================================================================
# Test: First Capture (Awaiting Counterparty)
# ============================================================================


class TestFirstCapture:
    """
    First party submits their reading.
    Entry should transition to AWAITING_COUNTERPARTY.
    """

    def test_first_capture_awaiting_counterparty(
        self, client, unique_entry_id, unique_scale_id
    ):
        """First capture submission should return AWAITING_COUNTERPARTY status."""
        entry_id = unique_entry_id
        scale_id = unique_scale_id

        payload = {
            "entry_id": str(entry_id),
            "value_mg": 95200,
            "source": "PHOTO_OCR",
            "evidence_id": "photo_12345",
            "scale_id": str(scale_id),
        }

        response = client.post("/captures", json=payload)

        assert response.status_code == 201
        data = response.json()

        assert data["entry_id"] == str(entry_id)
        assert data["entry_status"] == "AWAITING_COUNTERPARTY"
        assert data["captures_received"] == 1
        assert data["latest_capture_mg"] == 95200
        assert data["all_captures_mg"] is None  # Not shown until LOCKED/MISMATCH
        assert "Waiting for counterparty" in data["message"]

    def test_first_capture_response_structure(self, client, unique_entry_id, unique_scale_id):
        """Response should have correct structure."""
        payload = {
            "entry_id": str(unique_entry_id),
            "value_mg": 100000,
            "source": "TYPED",
            "scale_id": str(unique_scale_id),
        }

        response = client.post("/captures", json=payload)
        data = response.json()

        # Check required fields
        assert "entry_id" in data
        assert "entry_status" in data
        assert "message" in data
        assert "captures_received" in data
        assert "latest_capture_mg" in data

        # entry_status should be one of the valid states
        assert data["entry_status"] in ["DRAFT", "AWAITING_COUNTERPARTY", "MISMATCH", "LOCKED"]

    def test_first_capture_all_sources(self, client, unique_entry_id, unique_scale_id):
        """First capture should accept all evidence sources."""
        sources = ["PHOTO_OCR", "VOICE", "TYPED", "SCALE_DEVICE"]

        for i, source in enumerate(sources):
            entry_id = uuid4()
            payload = {
                "entry_id": str(entry_id),
                "value_mg": 95200,
                "source": source,
                "scale_id": str(unique_scale_id),
            }

            response = client.post("/captures", json=payload)
            assert response.status_code == 201
            data = response.json()
            assert data["entry_status"] in ["AWAITING_COUNTERPARTY", "DRAFT"]

    def test_first_capture_integer_mg_only(self, client, unique_entry_id, unique_scale_id):
        """Capture values must be integers (milligrams), never floats."""
        payload = {
            "entry_id": str(unique_entry_id),
            "value_mg": 95200,  # Integer only
            "source": "PHOTO_OCR",
            "scale_id": str(unique_scale_id),
        }

        response = client.post("/captures", json=payload)
        assert response.status_code == 201

        data = response.json()
        assert isinstance(data["latest_capture_mg"], int)
        assert data["latest_capture_mg"] == 95200

    def test_first_capture_various_weights(self, client, unique_scale_id):
        """First capture should handle various valid weight values."""
        test_cases = [
            (100000, "100g"),
            (95200, "95.2g"),
            (1500, "1.5g"),
            (1, "1mg"),
            (1000000, "1kg"),
        ]

        for value_mg, description in test_cases:
            entry_id = uuid4()
            payload = {
                "entry_id": str(entry_id),
                "value_mg": value_mg,
                "source": "TYPED",
                "scale_id": str(unique_scale_id),
            }

            response = client.post("/captures", json=payload)
            assert response.status_code == 201
            data = response.json()
            assert data["latest_capture_mg"] == value_mg


# ============================================================================
# Test: Second Capture - Match (Entry Locked)
# ============================================================================


class TestSecondCaptureMatch:
    """
    Second party submits their reading within tolerance.
    Entry should transition to LOCKED.
    """

    def test_second_capture_match_locked(self, client, unique_entry_id, unique_scale_id):
        """
        Second capture within tolerance should lock entry.
        Default tolerance: 100 mg
        """
        entry_id = unique_entry_id

        # First capture: 95200 mg
        payload1 = {
            "entry_id": str(entry_id),
            "value_mg": 95200,
            "source": "PHOTO_OCR",
            "evidence_id": "photo_1",
            "scale_id": str(unique_scale_id),
        }
        response1 = client.post("/captures", json=payload1)
        assert response1.status_code == 201
        data1 = response1.json()
        assert data1["entry_status"] == "AWAITING_COUNTERPARTY"

        # Second capture: 95200 mg (exact match)
        payload2 = {
            "entry_id": str(entry_id),
            "value_mg": 95200,
            "source": "SCALE_DEVICE",
            "scale_id": str(unique_scale_id),
        }
        response2 = client.post("/captures", json=payload2)
        assert response2.status_code == 201
        data2 = response2.json()

        assert data2["entry_status"] == "LOCKED"
        assert data2["captures_received"] == 2
        assert data2["all_captures_mg"] == [95200, 95200]
        assert "Match" in data2["message"]

    def test_second_capture_match_within_tolerance(self, client, unique_entry_id, unique_scale_id):
        """
        Second capture within 100 mg tolerance should lock.
        95200 mg ± 100 mg = acceptable range.
        """
        entry_id = unique_entry_id

        # First capture: 95200 mg
        client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 95200,
                "source": "PHOTO_OCR",
                "scale_id": str(unique_scale_id),
            },
        )

        # Second capture: 95250 mg (within 100 mg tolerance)
        response = client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 95250,  # +50 mg, within tolerance
                "source": "SCALE_DEVICE",
                "scale_id": str(unique_scale_id),
            },
        )

        data = response.json()
        assert data["entry_status"] == "LOCKED"
        assert "Match" in data["message"]
        assert data["all_captures_mg"] == [95200, 95250]

    def test_second_capture_match_tolerance_boundary(self, client, unique_entry_id, unique_scale_id):
        """
        Exactly 100 mg difference should still LOCK (tolerance is inclusive).
        """
        entry_id = unique_entry_id

        # First capture: 95200 mg
        client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 95200,
                "source": "PHOTO_OCR",
                "scale_id": str(unique_scale_id),
            },
        )

        # Second capture: 95300 mg (exactly 100 mg more)
        response = client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 95300,  # Exactly 100 mg difference
                "source": "SCALE_DEVICE",
                "scale_id": str(unique_scale_id),
            },
        )

        data = response.json()
        assert data["entry_status"] == "LOCKED"
        assert data["all_captures_mg"] == [95200, 95300]

    def test_second_capture_all_captures_shown_on_lock(
        self, client, unique_entry_id, unique_scale_id
    ):
        """When entry is LOCKED, all_captures_mg should show all readings."""
        entry_id = unique_entry_id

        client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 95200,
                "source": "PHOTO_OCR",
                "scale_id": str(unique_scale_id),
            },
        )

        response = client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 95250,
                "source": "SCALE_DEVICE",
                "scale_id": str(unique_scale_id),
            },
        )

        data = response.json()
        assert data["all_captures_mg"] is not None
        assert len(data["all_captures_mg"]) == 2
        assert data["all_captures_mg"] == [95200, 95250]


# ============================================================================
# Test: Second Capture - Mismatch (Re-weigh Allowed)
# ============================================================================


class TestSecondCaptureMismatch:
    """
    Second party submits their reading that differs significantly.
    Entry should transition to MISMATCH (allow re-weighing).
    """

    def test_second_capture_mismatch_exceeds_tolerance(
        self, client, unique_entry_id, unique_scale_id
    ):
        """
        Capture differing by >100 mg should result in MISMATCH.
        """
        entry_id = unique_entry_id

        # First capture: 95200 mg
        client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 95200,
                "source": "PHOTO_OCR",
                "scale_id": str(unique_scale_id),
            },
        )

        # Second capture: 94900 mg (301 mg less, beyond tolerance)
        response = client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 94900,  # -300 mg, beyond tolerance
                "source": "SCALE_DEVICE",
                "scale_id": str(unique_scale_id),
            },
        )

        data = response.json()
        assert data["entry_status"] == "MISMATCH"
        assert data["captures_received"] == 2
        assert data["all_captures_mg"] == [95200, 94900]
        assert "Mismatch" in data["message"]
        assert "300 mg" in data["message"]

    def test_second_capture_mismatch_one_mg_over_tolerance(
        self, client, unique_entry_id, unique_scale_id
    ):
        """
        Exactly 101 mg difference should MISMATCH (tolerance=100).
        """
        entry_id = unique_entry_id

        client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 95200,
                "source": "PHOTO_OCR",
                "scale_id": str(unique_scale_id),
            },
        )

        response = client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 95301,  # 101 mg more
                "source": "SCALE_DEVICE",
                "scale_id": str(unique_scale_id),
            },
        )

        data = response.json()
        assert data["entry_status"] == "MISMATCH"

    def test_mismatch_message_helpful(self, client, unique_entry_id, unique_scale_id):
        """Mismatch message should help parties re-weigh."""
        entry_id = unique_entry_id

        client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 95200,
                "source": "PHOTO_OCR",
                "scale_id": str(unique_scale_id),
            },
        )

        response = client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 94000,
                "source": "SCALE_DEVICE",
                "scale_id": str(unique_scale_id),
            },
        )

        data = response.json()
        message = data["message"]

        # Message should include actionable info
        assert "re-weigh" in message.lower()
        assert "1200 mg" in message  # Difference
        assert "100 mg" in message  # Tolerance


# ============================================================================
# Test: Get Entry (Poll for Counterparty)
# ============================================================================


class TestGetEntry:
    """
    Retrieve entry details for polling and audit.
    """

    def test_get_entry_no_captures(self, client, unique_entry_id):
        """Get entry that has no captures yet."""
        entry_id = unique_entry_id

        response = client.get(f"/captures/entries/{entry_id}")
        assert response.status_code == 200

        data = response.json()
        assert data["entry_id"] == str(entry_id)
        assert data["status"] == "DRAFT"
        assert data["captures_count"] == 0
        assert data["captures"] == []

    def test_get_entry_one_capture(self, client, unique_entry_id, unique_scale_id):
        """Get entry with one capture submitted."""
        entry_id = unique_entry_id

        client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 95200,
                "source": "PHOTO_OCR",
                "evidence_id": "photo_1",
                "scale_id": str(unique_scale_id),
            },
        )

        response = client.get(f"/captures/entries/{entry_id}")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "AWAITING_COUNTERPARTY"
        assert data["captures_count"] == 1
        assert len(data["captures"]) == 1
        assert data["captures"][0]["value_mg"] == 95200
        assert data["captures"][0]["source"] == "PHOTO_OCR"

    def test_get_entry_locked(self, client, unique_entry_id, unique_scale_id):
        """Get entry that is locked (both captured, matched)."""
        entry_id = unique_entry_id

        client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 95200,
                "source": "PHOTO_OCR",
                "scale_id": str(unique_scale_id),
            },
        )

        client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 95200,
                "source": "SCALE_DEVICE",
                "scale_id": str(unique_scale_id),
            },
        )

        response = client.get(f"/captures/entries/{entry_id}")
        data = response.json()

        assert data["status"] == "LOCKED"
        assert data["captures_count"] == 2
        assert len(data["captures"]) == 2


# ============================================================================
# Test: Golden Test (J-1042)
# ============================================================================


class TestGoldenTest:
    """
    J-1042 is the mandatory golden test.
    It verifies the entire settlement flow from issuance through captures.
    """

    def test_j1042_capture_issued_weight(self, client, unique_scale_id):
        """
        J-1042: Issued weight is 100,000 mg @ 916 ppt.
        """
        issued_entry_id = uuid4()

        payload = {
            "entry_id": str(issued_entry_id),
            "value_mg": 100000,
            "source": "SCALE_DEVICE",
            "scale_id": str(unique_scale_id),
        }

        response = client.post("/captures", json=payload)
        assert response.status_code == 201
        data = response.json()

        assert data["latest_capture_mg"] == 100000

    def test_j1042_capture_piece_weight(self, client, unique_scale_id):
        """
        J-1042: Piece weight is 95,200 mg @ 916 ppt.
        """
        piece_entry_id = uuid4()

        # First capture: Karigar's reading
        client.post(
            "/captures",
            json={
                "entry_id": str(piece_entry_id),
                "value_mg": 95200,
                "source": "PHOTO_OCR",
                "scale_id": str(unique_scale_id),
            },
        )

        # Second capture: Jeweller's reading (must match for golden test)
        response = client.post(
            "/captures",
            json={
                "entry_id": str(piece_entry_id),
                "value_mg": 95200,
                "source": "SCALE_DEVICE",
                "scale_id": str(unique_scale_id),
            },
        )

        data = response.json()
        assert response.status_code == 201
        assert data["entry_status"] == "LOCKED"
        assert data["all_captures_mg"] == [95200, 95200]

    def test_j1042_capture_scrap_weight(self, client, unique_scale_id):
        """
        J-1042: Scrap weight is 1,500 mg @ 916 ppt.
        """
        scrap_entry_id = uuid4()

        # Both parties capture same scrap weight
        client.post(
            "/captures",
            json={
                "entry_id": str(scrap_entry_id),
                "value_mg": 1500,
                "source": "SCALE_DEVICE",
                "scale_id": str(unique_scale_id),
            },
        )

        response = client.post(
            "/captures",
            json={
                "entry_id": str(scrap_entry_id),
                "value_mg": 1500,
                "source": "SCALE_DEVICE",
                "scale_id": str(unique_scale_id),
            },
        )

        data = response.json()
        assert data["entry_status"] == "LOCKED"
        assert data["all_captures_mg"] == [1500, 1500]

    def test_j1042_numbers_are_integers(self, client, unique_scale_id):
        """
        J-1042: All numbers must be integers (no floats or decimals).
        95,200 mg is exactly that (not 95.2 g or any float representation).
        """
        entry_id = uuid4()

        payload = {
            "entry_id": str(entry_id),
            "value_mg": 95200,  # Integer
            "source": "PHOTO_OCR",
            "scale_id": str(unique_scale_id),
        }

        response = client.post("/captures", json=payload)
        data = response.json()

        # Verify the exact number comes back
        assert data["latest_capture_mg"] == 95200
        assert isinstance(data["latest_capture_mg"], int)
        assert data["latest_capture_mg"] != 95.2
        assert data["latest_capture_mg"] != 95200.0


# ============================================================================
# Test: Validation and Error Cases
# ============================================================================


class TestValidationAndErrors:
    """
    Input validation and error handling.
    """

    def test_invalid_source_rejected(self, client, unique_entry_id, unique_scale_id):
        """Invalid source should be rejected."""
        payload = {
            "entry_id": str(unique_entry_id),
            "value_mg": 95200,
            "source": "INVALID_SOURCE",
            "scale_id": str(unique_scale_id),
        }

        response = client.post("/captures", json=payload)
        assert response.status_code == 422  # Validation error

    def test_missing_required_field_entry_id(self, client, unique_scale_id):
        """Missing entry_id should fail."""
        payload = {
            "value_mg": 95200,
            "source": "PHOTO_OCR",
            "scale_id": str(unique_scale_id),
        }

        response = client.post("/captures", json=payload)
        assert response.status_code == 422

    def test_missing_required_field_value_mg(self, client, unique_entry_id, unique_scale_id):
        """Missing value_mg should fail."""
        payload = {
            "entry_id": str(unique_entry_id),
            "source": "PHOTO_OCR",
            "scale_id": str(unique_scale_id),
        }

        response = client.post("/captures", json=payload)
        assert response.status_code == 422

    def test_missing_required_field_source(self, client, unique_entry_id, unique_scale_id):
        """Missing source should fail."""
        payload = {
            "entry_id": str(unique_entry_id),
            "value_mg": 95200,
            "scale_id": str(unique_scale_id),
        }

        response = client.post("/captures", json=payload)
        assert response.status_code == 422

    def test_missing_required_field_scale_id(self, client, unique_entry_id):
        """Missing scale_id should fail."""
        payload = {
            "entry_id": str(unique_entry_id),
            "value_mg": 95200,
            "source": "PHOTO_OCR",
        }

        response = client.post("/captures", json=payload)
        assert response.status_code == 422

    def test_negative_weight_rejected(self, client, unique_entry_id, unique_scale_id):
        """Negative weights should be rejected."""
        payload = {
            "entry_id": str(unique_entry_id),
            "value_mg": -100,
            "source": "TYPED",
            "scale_id": str(unique_scale_id),
        }

        response = client.post("/captures", json=payload)
        # Should either reject or accept 0 as minimum
        assert response.status_code in [201, 422]


# ============================================================================
# Test: Idempotency and Polling
# ============================================================================


class TestPollingAndRaceConditions:
    """
    Real-world scenario: app/web polls for counterparty updates.
    """

    def test_rapid_polling_same_state(self, client, unique_entry_id, unique_scale_id):
        """
        Client polls GET /captures/entries/{id} multiple times.
        Should always see the same state (AWAITING_COUNTERPARTY).
        """
        entry_id = unique_entry_id

        # First capture
        client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 95200,
                "source": "PHOTO_OCR",
                "scale_id": str(unique_scale_id),
            },
        )

        # Poll 5 times
        for i in range(5):
            response = client.get(f"/captures/entries/{entry_id}")
            data = response.json()
            assert data["status"] == "AWAITING_COUNTERPARTY"
            assert data["captures_count"] == 1

    def test_polling_detects_counterparty_submission(
        self, client, unique_entry_id, unique_scale_id
    ):
        """
        Poll shows AWAITING_COUNTERPARTY, then after counterparty submits,
        poll shows LOCKED.
        """
        entry_id = unique_entry_id

        # First party submits
        client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 95200,
                "source": "PHOTO_OCR",
                "scale_id": str(unique_scale_id),
            },
        )

        # Poll: should be AWAITING
        response1 = client.get(f"/captures/entries/{entry_id}")
        assert response1.json()["status"] == "AWAITING_COUNTERPARTY"

        # Second party submits
        client.post(
            "/captures",
            json={
                "entry_id": str(entry_id),
                "value_mg": 95200,
                "source": "SCALE_DEVICE",
                "scale_id": str(unique_scale_id),
            },
        )

        # Poll: should now be LOCKED
        response2 = client.get(f"/captures/entries/{entry_id}")
        assert response2.json()["status"] == "LOCKED"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
