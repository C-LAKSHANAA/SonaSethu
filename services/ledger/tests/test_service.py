"""
Test ledger service endpoints and functionality.
"""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    """Create test client for ledger service."""
    # Import here to avoid circular imports
    from services.ledger.main import app
    return TestClient(app)


class TestLedgerService:
    """Test suite for ledger service."""

    def test_health_check(self, client):
        """Health check endpoint returns 200 and healthy status."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
        assert response.json()["service"] == "ledger"

    def test_root_endpoint(self, client):
        """Root endpoint returns service info."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "SonaSetu Ledger"
        assert "docs" in data
        assert "health" in data
