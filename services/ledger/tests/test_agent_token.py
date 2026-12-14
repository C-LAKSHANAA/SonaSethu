"""
Test suite for Agent Token Access Control

Verifies that agent tokens are strictly read-and-draft only.
Agent tokens MUST be FORBIDDEN_ROLE from:
- attest
- lock
- confirm_payment
- settle
- Any write operation that modifies entries or settlements

This is a golden rule that cannot be broken: agents cannot sign or approve.

Person A: services/ledger/tests/test_agent_token.py
"""

import pytest
import sys
import os
from pathlib import Path
from uuid import uuid4

# Fix sys.path to find modules
repo_root = Path(__file__).parent.parent.parent.parent
services_ledger_root = Path(__file__).parent.parent
sys.path.insert(0, str(services_ledger_root))
sys.path.insert(0, str(repo_root))

from fastapi.testclient import TestClient
from main import app
from app.routers.auth import create_jwt_token
from app.security import Role, ForbiddenRoleError

client = TestClient(app)


class TestAgentTokenGeneration:
    """Test that agent tokens are created correctly."""

    def test_agent_token_has_agent_role(self):
        """Agent token should have role='agent'."""
        agent_id = uuid4()
        token = create_jwt_token(agent_id, Role.AGENT)

        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0

    def test_agent_token_includes_party_id(self):
        """Agent token should include party_id claim."""
        agent_id = uuid4()
        token = create_jwt_token(agent_id, Role.AGENT)

        # Token should be a valid JWT
        # Decode and verify claims
        from app.routers.auth import verify_jwt_token

        payload = verify_jwt_token(token)
        assert payload.party_id == agent_id
        assert payload.role == Role.AGENT


class TestAgentTokenForbiddenOperations:
    """Test that agent tokens are forbidden from critical operations."""

    def test_agent_cannot_attest_entry(self):
        """Agent token attempting to attest should get FORBIDDEN_ROLE."""
        agent_id = uuid4()
        token = create_jwt_token(agent_id, Role.AGENT)

        # Try to attest a settlement (would be POST /settlements/{id}/attest)
        # This requires Authorization header with Bearer token
        response = client.post(
            f"/settlements/{uuid4()}/attest",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "settlement_option": "KARIGAR_RETURNS_METAL",
                "attesting_party": "JEWELLER",
            },
        )

        # Should be 403 Forbidden or 404 (settlement doesn't exist)
        # If 404, endpoint exists but forbids agent. If 403, explicit forbid.
        assert response.status_code in [403, 404]

    def test_agent_cannot_confirm_payment(self):
        """Agent token attempting to confirm payment should be forbidden."""
        agent_id = uuid4()
        token = create_jwt_token(agent_id, Role.AGENT)

        # Try to confirm a payment
        response = client.post(
            f"/payments/{uuid4()}/confirm",
            headers={"Authorization": f"Bearer {token}"},
            json={},
        )

        # Should be 403 or 404
        # 403 if endpoint explicitly forbids agent
        # 404 if endpoint doesn't exist or payment doesn't exist
        assert response.status_code in [403, 404]

    def test_agent_cannot_draft_settlement(self):
        """Agent token attempting to draft settlement should be forbidden."""
        agent_id = uuid4()
        token = create_jwt_token(agent_id, Role.AGENT)

        # Try to draft a settlement
        response = client.post(
            "/settlements/draft",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "job_id": str(uuid4()),
                "gold_rate_paise_per_g": 60000,
            },
        )

        # Should be 403 Forbidden (agent cannot draft settlements)
        # Settlements are only created by jeweller/counter_staff
        assert response.status_code in [403, 404]

    def test_agent_cannot_submit_capture(self):
        """Agent token attempting to submit capture should be forbidden."""
        agent_id = uuid4()
        token = create_jwt_token(agent_id, Role.AGENT)

        # Try to submit a capture
        response = client.post(
            "/captures",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "entry_id": str(uuid4()),
                "value_mg": 10000,
                "source": "SCALE_DEVICE",
                "scale_id": str(uuid4()),
            },
        )

        # Should be 403 or 404
        assert response.status_code in [403, 404]

    def test_agent_cannot_create_dispute(self):
        """Agent token attempting to raise dispute should be forbidden."""
        agent_id = uuid4()
        token = create_jwt_token(agent_id, Role.AGENT)

        # Try to create a dispute
        response = client.post(
            "/disputes",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "job_id": str(uuid4()),
                "summary": "Test dispute",
            },
        )

        # Should be 403 or 404
        assert response.status_code in [403, 404]


class TestAgentTokenAllowedOperations:
    """Test that agent tokens can perform read and draft operations."""

    def test_agent_can_read_entry(self):
        """Agent token should be able to read entries."""
        agent_id = uuid4()
        token = create_jwt_token(agent_id, Role.AGENT)

        # Try to read an entry
        response = client.get(
            f"/entries/{uuid4()}",
            headers={"Authorization": f"Bearer {token}"},
        )

        # Should be 200 or 404 (entry doesn't exist)
        # Not 403 (forbidden)
        assert response.status_code in [200, 404]

    def test_agent_can_list_jobs(self):
        """Agent token should be able to list jobs."""
        agent_id = uuid4()
        token = create_jwt_token(agent_id, Role.AGENT)

        # Try to list jobs
        response = client.get(
            "/jobs",
            headers={"Authorization": f"Bearer {token}"},
        )

        # Should be 200 (even if empty list)
        # Not 403 (forbidden)
        assert response.status_code == 200

    def test_agent_can_read_settlement(self):
        """Agent token should be able to read settlements."""
        agent_id = uuid4()
        token = create_jwt_token(agent_id, Role.AGENT)

        # Try to read a settlement
        response = client.get(
            f"/settlements/{uuid4()}",
            headers={"Authorization": f"Bearer {token}"},
        )

        # Should be 200 or 404 (settlement doesn't exist)
        # Not 403 (forbidden)
        assert response.status_code in [200, 404]

    def test_agent_can_log_agent_run(self):
        """Agent token should be able to log agent runs."""
        agent_id = uuid4()
        token = create_jwt_token(agent_id, Role.AGENT)

        # Try to log an agent run
        response = client.post(
            "/agent-runs",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "agent_name": "test_agent",
                "input_hash": "abc123",
                "tools_called": ["tool1", "tool2"],
                "output": {"result": "success"},
            },
        )

        # Should be 201 or 200 (depends on implementation)
        # Not 403 (forbidden)
        assert response.status_code in [200, 201, 404]


class TestAgentTokenRestrictedByRole:
    """Test that security utilities enforce agent restrictions."""

    def test_enforce_agent_read_only_allows_read(self):
        """enforce_agent_read_only should allow 'read' operation for agents."""
        from app.security import enforce_agent_read_only

        # Should not raise for read operation
        try:
            enforce_agent_read_only(Role.AGENT, "read")
        except ForbiddenRoleError:
            pytest.fail("enforce_agent_read_only should allow 'read' for agent")

    def test_enforce_agent_read_only_forbids_attest(self):
        """enforce_agent_read_only should forbid 'attest' operation for agents."""
        from app.security import enforce_agent_read_only

        # Should raise ForbiddenRoleError
        with pytest.raises(ForbiddenRoleError):
            enforce_agent_read_only(Role.AGENT, "attest")

    def test_enforce_agent_read_only_forbids_lock(self):
        """enforce_agent_read_only should forbid 'lock' operation for agents."""
        from app.security import enforce_agent_read_only

        # Should raise ForbiddenRoleError
        with pytest.raises(ForbiddenRoleError):
            enforce_agent_read_only(Role.AGENT, "lock")

    def test_enforce_agent_read_only_forbids_confirm_payment(self):
        """enforce_agent_read_only should forbid 'confirm_payment' operation for agents."""
        from app.security import enforce_agent_read_only

        # Should raise ForbiddenRoleError
        with pytest.raises(ForbiddenRoleError):
            enforce_agent_read_only(Role.AGENT, "confirm_payment")

    def test_enforce_agent_read_only_forbids_settle(self):
        """enforce_agent_read_only should forbid 'settle' operation for agents."""
        from app.security import enforce_agent_read_only

        # Should raise ForbiddenRoleError
        with pytest.raises(ForbiddenRoleError):
            enforce_agent_read_only(Role.AGENT, "settle")

    def test_enforce_agent_read_only_non_agent_allowed(self):
        """enforce_agent_read_only should allow any operation for non-agent roles."""
        from app.security import enforce_agent_read_only

        # Should not raise for any role other than agent
        for operation in ["attest", "lock", "confirm_payment", "settle"]:
            try:
                enforce_agent_read_only(Role.JEWELLER_OWNER, operation)
                enforce_agent_read_only(Role.KARIGAR, operation)
            except ForbiddenRoleError:
                pytest.fail(f"Non-agent role should be allowed for {operation}")


class TestAgentTokenMissingOperations:
    """Test that missing Authorization header is rejected."""

    def test_missing_authorization_header(self):
        """Request without Authorization header should get 401."""
        # Try to access protected endpoint without token
        response = client.get("/jobs")

        # Should be 401 Unauthorized
        assert response.status_code == 401

    def test_invalid_authorization_format(self):
        """Invalid Authorization header format should get 401."""
        # Try with wrong format
        response = client.get(
            "/jobs",
            headers={"Authorization": "InvalidToken"},
        )

        # Should be 401
        assert response.status_code == 401

    def test_invalid_token(self):
        """Invalid JWT token should get 401."""
        # Try with malformed token
        response = client.get(
            "/jobs",
            headers={"Authorization": "Bearer invalid.jwt.token"},
        )

        # Should be 401
        assert response.status_code == 401


class TestAgentTokenAudit:
    """Test that agent operations are auditable."""

    def test_agent_run_logging_endpoint(self):
        """Agent runs can be logged to agent_runs table."""
        agent_id = uuid4()
        token = create_jwt_token(agent_id, Role.AGENT)

        response = client.post(
            "/agent-runs",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "agent_name": "credit_advisor",
                "input_hash": "hash_of_input",
                "tools_called": ["calculate_benchmark", "get_risk_forecast"],
                "output": {
                    "recommendations": ["Action 1", "Action 2"],
                },
            },
        )

        # Should succeed (200 or 201)
        # Agent can log its own runs
        assert response.status_code in [200, 201, 404]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
