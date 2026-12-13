"""Router tests for app/routers/documents.py with a fake repository (views as plain dicts)."""
from __future__ import annotations

import base64
import dataclasses
import io
import sys
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

LEDGER = Path(__file__).resolve().parents[3]
if str(LEDGER) not in sys.path:
    sys.path.insert(0, str(LEDGER))
from app.analytics.tests.standins import ensure_app_importable  # noqa: E402

ensure_app_importable()

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import app.routers.analytics as A  # noqa: E402
import app.routers.documents as D  # noqa: E402

from . import fixtures as F  # noqa: E402

needs_pdf = pytest.mark.skipif(not F.PDF_OK, reason=F.NEEDS_PDF)

RAVI = UUID("0906b735-3900-48e9-8bab-083af8e3ee03")
MANJU = UUID("39bb1c38-8a5b-4052-822a-d8e5f1539a89")
LAKSHMI = UUID("11111111-1111-4111-8111-111111111111")
ENTRY = UUID(F.ISSUE_ID)
SETTLEMENT = UUID(F.STATEMENT.settlement_id)
J1042 = UUID("631c2df0-b3da-4524-856a-8b03be4f5405")
DISPUTE = UUID(F.DISPUTE.dispute_id)
NOW = datetime(2026, 12, 13, 10, 0, tzinfo=timezone.utc)
SECRET = "s" * 40
LOSS_TABLE = {(91600, 88577): 330}  # finegold.calculate_loss_bp for J-1042 (checked in the analytics tests)


@dataclass
class Snap:
    job_id: UUID = J1042
    jeweller_id: UUID = RAVI
    karigar_id: UUID = MANJU
    design_category: str = "necklace"
    technique: str = "handmade"
    purity_ppt: int = 916
    issued_gross_mg: int = 100000
    issued_fine_mg: int = 91600
    piece_fine_mg: int = 87203
    scrap_fine_mg: int = 1374
    pending_recoverable_mg: int = 0
    returned_at: datetime = datetime(2026, 12, 4, 6, 0, tzinfo=timezone.utc)


def view(doc, **extra):
    d = dataclasses.asdict(doc)
    d.update(jeweller_id=RAVI, karigar_id=MANJU, **extra)
    return d


class FakeRepo:
    def __init__(self):
        self.receipts = {ENTRY: view(F.RECEIPT)}
        st = view(F.STATEMENT, job_id=J1042)
        st.pop("benchmark")  # the router adds it from the analytics
        self.statements = {SETTLEMENT: st}
        self.challans = {J1042: view(F.CHALLAN)}
        self.disputes = {DISPUTE: view(F.DISPUTE)}
        self.credentials: dict[str, dict] = {}
        self.itc04_calls: list = []

    async def get_receipt_view(self, entry_id):
        return self.receipts.get(entry_id)

    async def get_statement_view(self, settlement_id):
        return self.statements.get(settlement_id)

    async def get_challan_view(self, job_id):
        return self.challans.get(job_id)

    async def get_dispute_pack_view(self, dispute_id):
        return self.disputes.get(dispute_id)

    async def get_itc04_jobs(self, jeweller_id, start, end):
        self.itc04_calls.append((jeweller_id, start, end))
        return [dataclasses.asdict(j) for j in F.ITC04]

    async def get_job_snapshot(self, job_id):
        return Snap() if job_id == J1042 else None

    async def get_closed_jobs(self, jeweller_id, karigar_id=None, category=None, limit=200):
        return []

    async def get_party(self, party_id):
        return {"name": "Manjunath K."} if party_id == MANJU else {"name": "Ravi Jewellers"}

    async def get_dual_signed_events(self, party_id, role, event_types=None, limit=500):
        return []

    async def save_credential(self, token_id, party_id, snapshot, seal, issued_at, expires_at):
        self.credentials[token_id] = {"party_id": party_id, "snapshot": snapshot, "seal": seal}

    async def get_credential(self, token_id):
        return self.credentials.get(token_id)


@pytest.fixture
def repo():
    return FakeRepo()


@pytest.fixture
def client(repo, monkeypatch):
    monkeypatch.setattr(A, "loss_bp", lambda a, b: LOSS_TABLE[(a, min(b, a))])
    monkeypatch.setenv("CREDENTIAL_SECRET", SECRET)
    app = FastAPI()
    app.include_router(A.router)
    app.include_router(D.router)
    app.dependency_overrides[A.get_analytics_repository] = lambda: repo
    app.dependency_overrides[D.get_now] = lambda: NOW
    c = TestClient(app)

    def as_(party, role):
        app.dependency_overrides[D.get_current_user] = lambda: D.TokenPayload(party_id=party, role=role, exp=0)
        return c
    c.as_ = as_  # type: ignore[attr-defined]
    c.now = lambda t: app.dependency_overrides.__setitem__(D.get_now, lambda: t)  # type: ignore[attr-defined]
    return c


def text_of(pdf: bytes) -> str:
    pypdf = pytest.importorskip("pypdf")
    return "\n".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(pdf)).pages)


# ------------------------------------------------------------------ PDFs


@needs_pdf
def test_receipt_for_both_sides(client):
    for party, role in ((RAVI, "jeweller_owner"), (MANJU, "karigar")):
        r = client.as_(party, role).get(f"/documents/receipt/{ENTRY}")
        assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
        assert 'filename="receipt-J-1042-issue.pdf"' in r.headers["content-disposition"]
        assert "91.600 g" in text_of(r.content)


@pytest.mark.parametrize("party,role", [(LAKSHMI, "jeweller_owner"), (UUID(int=7), "karigar"), (RAVI, "customer")])
def test_documents_forbidden_for_others(client, party, role):
    for path in (f"/documents/receipt/{ENTRY}", f"/documents/statement/{SETTLEMENT}", f"/documents/challan/{J1042}",
                 f"/disputes/{DISPUTE}/pack"):
        r = client.as_(party, role).get(path)
        assert r.status_code == 403 and r.json()["error"]["code"] == "FORBIDDEN", path


@needs_pdf
def test_statement_carries_the_benchmark_band_from_the_analytics(client):
    r = client.as_(MANJU, "karigar").get(f"/documents/statement/{SETTLEMENT}")
    assert r.status_code == 200
    text = text_of(r.content)
    for s in ("91.600 g", "87.203 g", "1.374 g", "3.023 g", "3.30%", "2.748 g", "0.275 g", "Borderline", "₹39,196.25"):
        assert s in text, s


@needs_pdf
def test_same_request_same_bytes(client):
    a = client.as_(RAVI, "jeweller_owner").get(f"/documents/statement/{SETTLEMENT}").content
    b = client.as_(MANJU, "karigar").get(f"/documents/statement/{SETTLEMENT}").content
    assert a == b


@needs_pdf
def test_challan_and_dispute_pack(client):
    pypdf = pytest.importorskip("pypdf")
    r = client.as_(RAVI, "jeweller_owner").get(f"/documents/challan/{J1042}")
    assert r.status_code == 200 and len(pypdf.PdfReader(io.BytesIO(r.content)).pages) == 3
    assert 'filename="challan-RJ-2627-000042.pdf"' in r.headers["content-disposition"]
    r = client.as_(MANJU, "karigar").get(f"/disputes/{DISPUTE}/pack")
    assert r.status_code == 200 and "0.250 g" in text_of(r.content)


def test_missing_and_incomplete_views(client, repo):
    r = client.as_(RAVI, "jeweller_owner").get(f"/documents/receipt/{UUID(int=3)}")
    assert r.status_code == 404 and r.json()["error"]["code"] == "NOT_FOUND"
    del repo.receipts[ENTRY]["entry_hash"]
    r = client.as_(RAVI, "jeweller_owner").get(f"/documents/receipt/{ENTRY}")
    assert r.status_code == 500 and r.json()["error"]["code"] == "VIEW_INCOMPLETE"
    assert "entry_hash" in r.json()["error"]["details"]["reason"]


def test_a_float_weight_from_the_ledger_is_refused(client, repo):
    repo.receipts[ENTRY]["gross_mg"] = 100000.0
    r = client.as_(RAVI, "jeweller_owner").get(f"/documents/receipt/{ENTRY}")
    assert r.status_code == 500 and r.json()["error"]["code"] == "VIEW_INCOMPLETE"


def test_not_wired(client):
    client.app.dependency_overrides[A.get_analytics_repository] = lambda: None
    for path in (f"/documents/receipt/{ENTRY}", "/documents/itc04?period_start=2026-04-01&period_end=2027-03-31"):
        assert client.as_(RAVI, "jeweller_owner").get(path).status_code == 503


# ------------------------------------------------------------------ ITC-04


def test_itc04_for_the_owner_only(client, repo):
    from app.documents import itc04_csv
    r = client.as_(RAVI, "jeweller_owner").get("/documents/itc04", params={"period_start": "2026-04-01", "period_end": "2027-03-31"})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert r.text == itc04_csv(F.ITC04)
    assert repo.itc04_calls == [(RAVI, date(2026, 4, 1), date(2027, 3, 31))]
    for party, role in ((MANJU, "karigar"), (RAVI, "counter_staff"), (RAVI, "agent")):
        r = client.as_(party, role).get("/documents/itc04", params={"period_start": "2026-04-01", "period_end": "2027-03-31"})
        assert r.status_code == 403


def test_itc04_period_checks(client):
    r = client.as_(RAVI, "jeweller_owner").get("/documents/itc04", params={"period_start": "2027-04-01", "period_end": "2026-04-01"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "BAD_PERIOD"


# ------------------------------------------------------------------ Sona Patra


def _share(client, days=30):
    return client.as_(MANJU, "karigar").post("/profiles/share", json={"expires_in_days": days})


def test_share_and_check_a_sona_patra(client, repo):
    r = _share(client)
    assert r.status_code == 201, r.text
    body = r.json()
    token = body["token"]
    assert len(token) == 44 and body["credential_url"] == f"http://localhost:3000/credential/{token}"
    assert base64.b64decode(body["qr_code"]).startswith(b"\x89PNG")
    assert body["expires_at"] == "2027-01-12T10:00:00Z"
    pub = client.get(f"/public/credentials/{token}")  # no login needed
    assert pub.status_code == 200
    c = pub.json()
    assert c["holder_name"] == "Manjunath K." and c["role"] == "karigar" and c["signature_ok"] is True
    assert c["components"] and set(c) == {"holder_name", "role", "issued_at", "expires_at", "signature_ok", "components"}
    if F.PDF_OK:
        assert client.get(f"/public/credentials/{token}/pdf").headers["content-type"] == "application/pdf"


def test_tampered_record_is_not_signed(client, repo):
    token = _share(client).json()["token"]
    stored = next(iter(repo.credentials.values()))
    stored["snapshot"] = {**stored["snapshot"], "holder_name": "Someone else"}
    c = client.get(f"/public/credentials/{token}").json()
    assert c["signature_ok"] is False and c["components"] == []
    assert client.get(f"/public/credentials/{token}/pdf").status_code == 409


def test_forged_token_is_unknown(client):
    _share(client)
    assert client.get("/public/credentials/" + "A" * 44).status_code == 404
    assert client.get("/public/credentials/short").status_code == 404


def test_expired_link_shows_nothing_but_the_dates(client):
    token = _share(client, days=1).json()["token"]
    client.now(NOW + timedelta(days=2))
    c = client.get(f"/public/credentials/{token}").json()
    assert c["components"] == [] and c["signature_ok"] is True
    assert client.get(f"/public/credentials/{token}/pdf").status_code == 410


@pytest.mark.parametrize("days", [0, 91, "30", 1.5, None])
def test_share_validation(client, days):
    r = client.as_(MANJU, "karigar").post("/profiles/share", json={"expires_in_days": days})
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_share_needs_the_secret_and_a_profile_role(client, monkeypatch):
    assert client.as_(RAVI, "counter_staff").post("/profiles/share", json={"expires_in_days": 30}).status_code == 403
    monkeypatch.delenv("CREDENTIAL_SECRET")
    r = _share(client)
    assert r.status_code == 503 and r.json()["error"]["code"] == "CREDENTIAL_SECRET_MISSING"
