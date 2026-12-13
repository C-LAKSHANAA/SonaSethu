import os

import pytest

# Tests never use real credentials or paid APIs, whatever is in the shell.
for key in ("LEDGER_BASE_URL", "AGENT_TOKEN", "LYZR_API_KEY", "SARVAM_API_KEY", "WHATSAPP_TOKEN",
            "WHATSAPP_PHONE_ID", "TELEGRAM_BOT_TOKEN", "AGENTS_INTERNAL_TOKEN", "SCHEDULER_ENABLED"):
    os.environ.pop(key, None)
os.environ["WHATSAPP_VERIFY_TOKEN"] = "test-verify-token"
os.environ["WHATSAPP_APP_SECRET"] = "test-app-secret"
os.environ["SIMULATOR_ENABLED"] = "1"
os.environ["SONASETU_SKIP_DOTENV"] = "1"   # never read a real .env in tests


@pytest.fixture
def anyio_backend():
    return "asyncio"


import httpx  # noqa: E402

from app.config import load_settings  # noqa: E402
from app.services import build_services  # noqa: E402

KARIGAR = "919100000101"       # Manjunath, works for 3 jewellers
KARIGAR_2 = "919100000102"     # Rakesh, works for Ravi Jewellers only
HELPER = "919100000201"        # Suresh, Manjunath's helper
JEWELLER = "919100000001"      # Ravi Jewellers
JEWELLER_2 = "919100000002"    # Lakshmi Gold House


@pytest.fixture
def services():
    return build_services(load_settings())


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture
def say(client):
    """Send a simulator message and return the JSON result."""
    def _say(sender: str, **body):
        r = client.post("/simulator/messages", json={"sender": sender, **body})
        assert r.status_code == 200, r.text
        return r.json()
    return _say


def mock_transport(handler):
    return httpx.MockTransport(handler)
