import os
import sys
import tempfile
from pathlib import Path

_db = Path(tempfile.mkdtemp()) / "test.db"
os.environ.update({"DATABASE_URL": f"sqlite:///{_db}", "DEMO_LOGIN_CODE": "123456", "SEED_DEMO": "true", "APP_ENV": "test",
                   "JWT_SECRET": "test-secret-" + "x" * 40, "CORS_ORIGINS": "http://localhost:3000"})
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT.parent.parent / "packages")]

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.seed import seed_demo  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_demo(db)
        db.commit()
    with TestClient(main.app) as c:
        yield c


@pytest.fixture()
def login(client):
    def _login(phone: str) -> dict:
        client.post("/auth/request-code", json={"phone": phone})
        r = client.post("/auth/verify", json={"phone": phone, "code": "123456"})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['token']}"}

    return _login


OWNER, COUNTER, MANJU, HELPER, REFINER, AGENT, ABDUL, LAKSHMI_OWNER = (
    "9000000001", "9000000002", "9000000003", "9000000004", "9000000005", "9000000006", "9000000007", "9000000011")


def job(client, h, ref):
    return next(j for j in client.get("/jobs", headers=h).json() if j["job_ref"] == ref)
