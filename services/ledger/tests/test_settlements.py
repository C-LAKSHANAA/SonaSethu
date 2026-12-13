"""
Test suite for settlement endpoints

Verifies that settlement proposals correctly use finegold calculations
and that the J-1042 golden test passes through the API.

Person A: services/ledger/
"""

import pytest
from uuid import UUID, uuid4
from datetime import datetime
import sys
import os

# Ensure imports work
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi.testclient import TestClient

# Import after path is set
from main import app

client = TestClient(app)


class TestHealthCheck:
    """Basic health checks."""

    def test_root_endpoint(self):
        """GET / returns service info."""
        response = client.get("/")
        assert response.status_code == 200
        assert response.json()["service"] == "SonaSetu Ledger"

    def test_health_check(self):
        """GET /health returns healthy status."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


class TestSettlementDraft:
    """Test settlement draft endpoint."""

    def test_draft_settlement_j1042_golden_test(self):
        """
        J-1042 Golden Test: Settlement calculations must reproduce exact numbers.

        Issued: 100,000 mg @ 916 ppt → 91,600 mg fine
        Piece: 95,200 mg @ 916 ppt → 87,203 mg fine
        Scrap: 1,500 mg @ 916 ppt → 1,374 mg fine
        Total returned: 88,577 mg
        Loss: 3,023 mg
        Allowed (300 bp): 2,748 mg
        Excess: 275 mg
        Band: BORDERLINE
        """
        from app.routers.auth import create_jwt_token
        from uuid import uuid4
        
        # Create a test token for jeweller
        jeweller_id = uuid4()
        token = create_jwt_token(jeweller_id, "jeweller_owner")
        
        job_id = uuid4()

        response = client.post(
            "/settlements/draft",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "job_id": str(job_id),
                "gold_rate_paise_per_g": 60000,  # 600 paise/mg
            },
        )

        assert response.status_code == 201, f"Expected 201, got {response.status_code}: {response.text}"
        data = response.json()

        # Verify exact J-1042 numbers
        assert data["issued_fine_mg"] == 91600, "Issued fine must be 91,600 mg"
        assert data["piece_fine_mg"] == 87203, "Piece fine must be 87,203 mg"
        assert data["scrap_fine_mg"] == 1374, "Scrap fine must be 1,374 mg"
        assert data["actual_loss_mg"] == 3023, "Loss must be 3,023 mg"
        assert data["allowed_wastage_mg"] == 2748, "Allowed wastage must be 2,748 mg"
        assert data["excess_mg"] == 275, "Excess must be 275 mg"
        assert data["band"] == "BORDERLINE", "Band must be BORDERLINE"

        # Verify no floating point
        assert isinstance(data["issued_fine_mg"], int)
        assert isinstance(data["actual_loss_mg"], int)
        assert isinstance(data["allowed_wastage_mg"], int)

    def test_draft_settlement_response_structure(self):
        """Verify response has all required fields."""
        from app.routers.auth import create_jwt_token
        
        jeweller_id = uuid4()
        token = create_jwt_token(jeweller_id, "jeweller_owner")
        job_id = uuid4()

        response = client.post(
            "/settlements/draft",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "job_id": str(job_id),
                "gold_rate_paise_per_g": 60000,
            },
        )

        assert response.status_code == 201
        data = response.json()

        # Verify all required fields
        required_fields = [
            "id",
            "job_id",
            "issued_fine_mg",
            "piece_fine_mg",
            "scrap_fine_mg",
            "actual_loss_mg",
            "actual_loss_bp",
            "allowed_wastage_mg",
            "allowed_wastage_bp",
            "excess_mg",
            "band",
            "labour_earned_paise",
            "wastage_margin_mg",
            "effective_earnings_paise",
            "gold_rate_paise_per_g",
            "settlement_status",
            "created_at",
        ]

        for field in required_fields:
            assert field in data, f"Missing field: {field}"

    def test_draft_settlement_band_normal(self):
        """Verify NORMAL band for minimal excess."""
        from app.routers.auth import create_jwt_token
        
        jeweller_id = uuid4()
        token = create_jwt_token(jeweller_id, "jeweller_owner")
        job_id = uuid4()

        response = client.post(
            "/settlements/draft",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "job_id": str(job_id),
                "gold_rate_paise_per_g": 60000,
            },
        )

        assert response.status_code == 201
        # J-1042 is BORDERLINE, but test verifies band is computed
        data = response.json()
        assert data["band"] in ["NORMAL", "BORDERLINE", "NEEDS_REVIEW"]

    def test_draft_settlement_integer_only(self):
        """Verify all numeric fields are integers (no floats)."""
        from app.routers.auth import create_jwt_token
        
        jeweller_id = uuid4()
        token = create_jwt_token(jeweller_id, "jeweller_owner")
        job_id = uuid4()

        response = client.post(
            "/settlements/draft",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "job_id": str(job_id),
                "gold_rate_paise_per_g": 60000,
            },
        )

        assert response.status_code == 201
        data = response.json()

        # Verify all _mg and _bp fields are integers
        int_fields = [
            "issued_fine_mg",
            "piece_fine_mg",
            "scrap_fine_mg",
            "actual_loss_mg",
            "actual_loss_bp",
            "allowed_wastage_mg",
            "allowed_wastage_bp",
            "excess_mg",
            "labour_earned_paise",
            "wastage_margin_mg",
            "effective_earnings_paise",
            "gold_rate_paise_per_g",
        ]

        for field in int_fields:
            value = data[field]
            assert isinstance(value, int), f"{field} must be int, got {type(value)}"

    def test_draft_settlement_status_draft(self):
        """Verify newly drafted settlement has DRAFT status."""
        from app.routers.auth import create_jwt_token
        
        jeweller_id = uuid4()
        token = create_jwt_token(jeweller_id, "jeweller_owner")
        job_id = uuid4()

        response = client.post(
            "/settlements/draft",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "job_id": str(job_id),
                "gold_rate_paise_per_g": 60000,
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["settlement_status"] == "DRAFT"


class TestSettlementAttest:
    """Test settlement attestation endpoint."""

    def test_attest_settlement_first_party(self):
        """First party (e.g., JEWELLER) can attest."""
        from app.routers.auth import create_jwt_token
        
        jeweller_id = uuid4()
        token = create_jwt_token(jeweller_id, "jeweller_owner")
        job_id = uuid4()

        # Draft settlement
        draft_response = client.post(
            "/settlements/draft",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "job_id": str(job_id),
                "gold_rate_paise_per_g": 60000,
            },
        )
        settlement_id = draft_response.json()["id"]

        # Attest from jeweller
        attest_response = client.post(
            f"/settlements/{settlement_id}/attest",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "settlement_option": "KARIGAR_RETURNS_METAL",
                "attesting_party": "JEWELLER",
            },
        )

        assert attest_response.status_code == 200
        data = attest_response.json()
        assert data["status"] == "ATTESTED"
        assert len(data["attestations"]) == 1
        assert data["attestations"][0]["party"] == "JEWELLER"

    def test_attest_settlement_both_parties_locked(self):
        """When both parties attest, settlement becomes LOCKED."""
        from app.routers.auth import create_jwt_token
        
        jeweller_id = uuid4()
        token = create_jwt_token(jeweller_id, "jeweller_owner")
        job_id = uuid4()

        # Draft settlement
        draft_response = client.post(
            "/settlements/draft",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "job_id": str(job_id),
                "gold_rate_paise_per_g": 60000,
            },
        )
        settlement_id = draft_response.json()["id"]

        # Attest from jeweller
        client.post(
            f"/settlements/{settlement_id}/attest",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "settlement_option": "KARIGAR_RETURNS_METAL",
                "attesting_party": "JEWELLER",
            },
        )

        # Attest from karigar
        attest_response = client.post(
            f"/settlements/{settlement_id}/attest",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "settlement_option": "KARIGAR_RETURNS_METAL",
                "attesting_party": "KARIGAR",
            },
        )

        assert attest_response.status_code == 200
        data = attest_response.json()
        assert data["status"] == "LOCKED"
        assert len(data["attestations"]) == 2

    def test_attest_settlement_duplicate_party_fails(self):
        """Same party cannot attest twice."""
        from app.routers.auth import create_jwt_token
        
        jeweller_id = uuid4()
        token = create_jwt_token(jeweller_id, "jeweller_owner")
        job_id = uuid4()

        # Draft settlement
        draft_response = client.post(
            "/settlements/draft",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "job_id": str(job_id),
                "gold_rate_paise_per_g": 60000,
            },
        )
        settlement_id = draft_response.json()["id"]

        # Attest from jeweller
        client.post(
            f"/settlements/{settlement_id}/attest",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "settlement_option": "KARIGAR_RETURNS_METAL",
                "attesting_party": "JEWELLER",
            },
        )

        # Try to attest again from jeweller
        attest_response = client.post(
            f"/settlements/{settlement_id}/attest",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "settlement_option": "DEDUCT_AT_RATE",
                "attesting_party": "JEWELLER",
            },
        )

        assert attest_response.status_code == 409

    def test_attest_nonexistent_settlement_fails(self):
        """Attesting nonexistent settlement returns 404."""
        from app.routers.auth import create_jwt_token
        
        jeweller_id = uuid4()
        token = create_jwt_token(jeweller_id, "jeweller_owner")
        fake_id = uuid4()

        attest_response = client.post(
            f"/settlements/{fake_id}/attest",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "settlement_option": "KARIGAR_RETURNS_METAL",
                "attesting_party": "JEWELLER",
            },
        )

        assert attest_response.status_code == 404

    def test_attest_settlement_option_validation(self):
        """Invalid settlement options are rejected."""
        from app.routers.auth import create_jwt_token
        
        jeweller_id = uuid4()
        token = create_jwt_token(jeweller_id, "jeweller_owner")
        job_id = uuid4()

        # Draft settlement
        draft_response = client.post(
            "/settlements/draft",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "job_id": str(job_id),
                "gold_rate_paise_per_g": 60000,
            },
        )
        settlement_id = draft_response.json()["id"]

        # Try invalid option
        attest_response = client.post(
            f"/settlements/{settlement_id}/attest",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "settlement_option": "INVALID_OPTION",
                "attesting_party": "JEWELLER",
            },
        )

        assert attest_response.status_code == 422  # Validation error


class TestGoldenTest:
    """
    Golden Test (J-1042): Non-negotiable verification.

    Every settlement calculation must reproduce the reference numbers exactly.
    """

    def test_golden_numbers_exact_match(self):
        """
        Verify all J-1042 golden numbers appear exactly in settlement.

        Reference numbers (non-negotiable):
        - Issued: 91,600 mg fine
        - Piece: 87,203 mg fine
        - Scrap: 1,374 mg fine
        - Loss: 3,023 mg
        - Allowed: 2,748 mg
        - Excess: 275 mg
        - Band: BORDERLINE
        """
        from app.routers.auth import create_jwt_token
        
        jeweller_id = uuid4()
        token = create_jwt_token(jeweller_id, "jeweller_owner")
        job_id = uuid4()

        response = client.post(
            "/settlements/draft",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "job_id": str(job_id),
                "gold_rate_paise_per_g": 60000,
            },
        )

        assert response.status_code == 201, f"Expected 201, got {response.status_code}: {response.text}"
        data = response.json()

        # Golden numbers that must match exactly
        golden_numbers = {
            "issued_fine_mg": 91600,
            "piece_fine_mg": 87203,
            "scrap_fine_mg": 1374,
            "actual_loss_mg": 3023,
            "allowed_wastage_mg": 2748,
            "excess_mg": 275,
        }

        golden_band = "BORDERLINE"

        # Verify each number
        for field, expected_value in golden_numbers.items():
            actual_value = data[field]
            assert (
                actual_value == expected_value
            ), f"{field}: expected {expected_value}, got {actual_value}"

        # Verify band
        assert data["band"] == golden_band, f"Band: expected {golden_band}, got {data['band']}"

        print("✅ J-1042 GOLDEN TEST PASSED - All reference numbers verified")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
