"""Router tests for app/routers/analytics.py with a fake repository (no database, no JWT).

Uses A's real app.routers.auth and app.security when they import; otherwise minimal stand-ins with the
same names and A's published rules (security.py on main), so this file also runs before main is merged.
"""
from __future__ import annotations

import sys
import types
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

LEDGER = Path(__file__).resolve().parents[3]  # services/ledger
if str(LEDGER) not in sys.path:
    sys.path.insert(0, str(LEDGER))


def _install_standins() -> None:
    from pydantic import BaseModel

    auth = types.ModuleType("app.routers.auth")

    class TokenPayload(BaseModel):
        party_id: UUID
        role: str
        exp: int = 0

    async def get_current_user() -> TokenPayload:  # always overridden in these tests
        raise RuntimeError("override get_current_user")

    auth.TokenPayload, auth.get_current_user = TokenPayload, get_current_user
    sec = types.ModuleType("app.security")
    sec.can_read_analytics = lambda role: role in ("jeweller_owner", "counter_staff", "karigar")

    def can_read_job(party_id, role, jeweller_id, karigar_id):
        if role == "agent":
            return True
        if role in ("jeweller_owner", "counter_staff"):
            return party_id == jeweller_id
        if role in ("karigar", "karigar_helper"):
            return party_id == karigar_id
        return False

    sec.can_read_job = can_read_job
    sys.modules["app.routers.auth"], sys.modules["app.security"] = auth, sec


try:
    import app.routers.auth  # noqa: F401
    import app.security  # noqa: F401
except Exception:
    _install_standins()

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import app.routers.analytics as R  # noqa: E402

RAVI = UUID("0906b735-3900-48e9-8bab-083af8e3ee03")
LAKSHMI = UUID("11111111-1111-4111-8111-111111111111")
MANJU = UUID("39bb1c38-8a5b-4052-822a-d8e5f1539a89")
OTHER_K = UUID("22222222-2222-4222-8222-222222222222")
J1042 = UUID("631c2df0-b3da-4524-856a-8b03be4f5405")
J1043 = UUID("33333333-3333-4333-8333-333333333333")
TODAY = date(2026, 12, 14)

# finegold.calculate_loss_bp for the inputs used here (J-1042: 91600 issued, 87203 + 1374 returned = 330 bp).
# A lookup table, not a formula: the real function is checked separately when finegold is installed.
LOSS_TABLE = {(91600, 88577): 330, (91600, 88943): 290, (91600, 91600): 0}


@dataclass
class Snap:
    job_id: UUID
    jeweller_id: UUID
    karigar_id: UUID
    design_category: str = "necklace"
    technique: str = "handmade"
    purity_ppt: int = 916
    issued_gross_mg: int | None = 100000
    issued_fine_mg: int = 91600
    piece_fine_mg: int = 87203
    scrap_fine_mg: int = 1374
    pending_recoverable_mg: int = 0
    returned_at: datetime | None = datetime(2026, 12, 4, 6, 0, tzinfo=timezone.utc)


@dataclass
class Plan:
    job_id: UUID
    jeweller_id: UUID
    karigar_id: UUID
    due_date: date | None
    design_category: str = "necklace"
    technique: str = "handmade"
    remaining: list = field(default_factory=lambda: [{"milestone_name": "setting", "template_days": 3},
                                                      {"milestone_name": "polishing", "template_days": 2}])


@dataclass
class Open:
    job_id: UUID
    due_date: date
    estimated_remaining_hours: float
    design_category: str = "necklace"
    technique: str = "handmade"


@dataclass
class Event:
    event_type: str
    job_id: UUID
    party_a_signed_at: datetime | None
    party_b_signed_at: datetime | None
    entry_hash: str = "h"
    data: dict = field(default_factory=dict)


SIGNED = datetime(2026, 11, 1, tzinfo=timezone.utc)


class FakeRepo:
    def __init__(self) -> None:
        self.snaps = {J1042: Snap(J1042, RAVI, MANJU)}
        self.plans = {J1043: Plan(J1043, RAVI, MANJU, date(2026, 12, 22))}
        self.calls: list[tuple] = []

    async def get_job_snapshot(self, job_id):
        return self.snaps.get(job_id)

    async def get_closed_jobs(self, jeweller_id, karigar_id=None, category=None, limit=200):
        self.calls.append(("closed", jeweller_id, karigar_id, category))
        return []

    async def get_job_plan(self, job_id):
        return self.plans.get(job_id)

    async def get_milestone_history(self, karigar_id, design_category, limit=50):
        return []

    async def get_open_jobs(self, karigar_id):
        return [Open(J1043, date(2026, 12, 18), 30.0), Open(UUID(int=5), date(2027, 1, 11), 116.0)]  # 30 + 116*7/28 = 59

    async def get_capacity_hours_per_week(self, karigar_id):
        return 48 if karigar_id == MANJU else None

    async def has_relationship(self, jeweller_id, karigar_id):
        return (jeweller_id, karigar_id) == (RAVI, MANJU)

    async def get_dual_signed_events(self, party_id, role, event_types=None, limit=500):
        return [Event("JOB_CLOSED", J1042, SIGNED, SIGNED, data={"design_category": "necklace", "due_date": "2026-12-10",
                                                                  "delivered_on": "2026-12-04", "within_allowance": False}),
                Event("PAYMENT", J1042, SIGNED, SIGNED, data={"method": "UPI", "days_to_payment": 1}),
                Event("PAYMENT", J1043, SIGNED, None, data={"method": "UPI", "days_to_payment": 1})]


@pytest.fixture
def repo():
    return FakeRepo()


@pytest.fixture
def client(repo, monkeypatch):
    monkeypatch.setattr(R, "loss_bp", lambda a, b: LOSS_TABLE[(a, min(b, a))])
    app = FastAPI()
    app.include_router(R.router)
    app.dependency_overrides[R.get_analytics_repository] = lambda: repo
    app.dependency_overrides[R.get_today] = lambda: TODAY
    c = TestClient(app)

    def as_(party: UUID, role: str) -> TestClient:
        app.dependency_overrides[R.get_current_user] = lambda: R.TokenPayload(party_id=party, role=role, exp=0)
        return c
    c.as_ = as_  # type: ignore[attr-defined]
    return c


# ------------------------------------------------------------------ benchmark


def test_golden_j1042_benchmark_is_borderline_for_both_sides(client):
    for party, role in ((RAVI, "jeweller_owner"), (MANJU, "karigar")):
        r = client.as_(party, role).get("/analytics/benchmark", params={"job_id": str(J1042)})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["band"] == "BORDERLINE" and body["actual_loss_bp"] == 330
        assert (body["expected_low_bp"], body["expected_high_bp"]) == (190, 310)
        assert body["job_id"] == str(J1042)
    # both sides got exactly the same evidence
    a = client.as_(RAVI, "jeweller_owner").get("/analytics/benchmark", params={"job_id": str(J1042)}).json()
    b = client.as_(MANJU, "karigar").get("/analytics/benchmark", params={"job_id": str(J1042)}).json()
    assert a == b


def test_benchmark_compares_across_the_shop_not_only_this_pair(client, repo):
    client.as_(RAVI, "jeweller_owner").get("/analytics/benchmark", params={"job_id": str(J1042)})
    assert repo.calls == [("closed", RAVI, None, None)]


def test_pending_recovery_is_subtracted(client, repo):
    repo.snaps[J1042].pending_recoverable_mg = 366  # 88577 + 366 = 88943 -> 290 bp net
    body = client.as_(MANJU, "karigar").get("/analytics/benchmark", params={"job_id": str(J1042)}).json()
    assert body["actual_loss_bp"] == 290 and body["band"] == "NORMAL"


@pytest.mark.parametrize("party,role", [(LAKSHMI, "jeweller_owner"), (OTHER_K, "karigar"), (RAVI, "agent"),
                                        (RAVI, "customer")])
def test_benchmark_forbidden_for_others(client, party, role):
    r = client.as_(party, role).get("/analytics/benchmark", params={"job_id": str(J1042)})
    assert r.status_code == 403
    assert set(r.json()["error"]) == {"code", "message", "details"}


def test_benchmark_errors_use_the_contract_body(client, repo):
    r = client.as_(RAVI, "jeweller_owner").get("/analytics/benchmark", params={"job_id": str(UUID(int=9))})
    assert r.status_code == 404 and r.json()["error"]["code"] == "JOB_NOT_FOUND"
    repo.snaps[J1042].returned_at = None
    r = client.as_(RAVI, "jeweller_owner").get("/analytics/benchmark", params={"job_id": str(J1042)})
    assert r.status_code == 409 and r.json()["error"]["code"] == "NOT_RETURNED"
    repo.snaps[J1042].returned_at = datetime(2026, 12, 4, tzinfo=timezone.utc)
    repo.snaps[J1042].design_category = "anklet"
    r = client.as_(RAVI, "jeweller_owner").get("/analytics/benchmark", params={"job_id": str(J1042)})
    assert r.status_code == 422 and r.json()["error"]["code"] == "NO_PRIOR_ROW"


def test_not_wired_is_503_not_a_guess(client):
    client.app.dependency_overrides[R.get_analytics_repository] = lambda: None
    for path in (f"/analytics/benchmark?job_id={J1042}", f"/analytics/risk?job_id={J1043}",
                 f"/analytics/capacity/{MANJU}", f"/profiles/{MANJU}"):
        r = client.as_(MANJU, "karigar").get(path)
        assert r.status_code == 503 and r.json()["error"]["code"] == "REPOSITORY_NOT_WIRED", path


# ------------------------------------------------------------------ risk


def test_risk_is_stable_for_the_same_day_and_uses_load(client):
    a = client.as_(RAVI, "jeweller_owner").get("/analytics/risk", params={"job_id": str(J1043)}).json()
    b = client.as_(MANJU, "karigar").get("/analytics/risk", params={"job_id": str(J1043)}).json()
    assert a == b
    assert set(a) == {"p_late", "expected_finish", "drivers", "level"}
    assert any("Other work is due" in d for d in a["drivers"])  # 59 h due against 48 h
    assert not any("%" in d or "hour" in d.lower() for d in a["drivers"])


def test_risk_forbidden_for_another_jeweller(client):
    assert client.as_(LAKSHMI, "jeweller_owner").get("/analytics/risk", params={"job_id": str(J1043)}).status_code == 403


# ------------------------------------------------------------------ capacity


def test_capacity_full_detail_for_the_karigar(client):
    r = client.as_(MANJU, "karigar").get(f"/analytics/capacity/{MANJU}")
    assert r.json() == {"level": "FULL", "utilisation_pct": 123}  # 59 / 48


def test_capacity_level_only_for_a_jeweller_he_works_with(client):
    r = client.as_(RAVI, "jeweller_owner").get(f"/analytics/capacity/{MANJU}")
    assert r.json() == {"level": "FULL"}


@pytest.mark.parametrize("party,role", [(LAKSHMI, "jeweller_owner"), (OTHER_K, "karigar"), (MANJU, "agent")])
def test_capacity_forbidden_otherwise(client, party, role):
    assert client.as_(party, role).get(f"/analytics/capacity/{MANJU}").status_code == 403


def test_capacity_not_set(client):
    r = client.as_(OTHER_K, "karigar").get(f"/analytics/capacity/{OTHER_K}")
    assert r.status_code == 409 and r.json()["error"]["code"] == "CAPACITY_NOT_SET"


# ------------------------------------------------------------------ profiles


def test_own_profile_counts_dual_signed_events_only(client):
    body = client.as_(MANJU, "karigar").get(f"/profiles/{MANJU}").json()
    c = {x["key"]: x for x in body["components"]}
    assert c["jobs_completed"]["value_text"] == "1 job"
    assert c["digital_payments"]["value_text"] == "1 UPI payment"  # the half-signed one is left out
    assert any("1 record signed by one side only was left out." == r for r in body["reasons"])


def test_someone_elses_profile_is_not_readable(client):
    r = client.as_(RAVI, "jeweller_owner").get(f"/profiles/{MANJU}")
    assert r.status_code == 403 and "Sona Patra" in r.json()["error"]["message"]


# ------------------------------------------------------------------ mapping


def test_demand_spreads_later_jobs_over_their_remaining_days():
    jobs = [Open(J1043, date(2026, 12, 18), 30.0), Open(UUID(int=5), date(2027, 1, 11), 116.0)]
    assert R.demand_next_7d(jobs, TODAY) == 59.0


def test_step_history_uses_gaps_between_confirmed_milestones():
    @dataclass
    class MH:
        job_id: Any
        milestones: list
        design_category: str = "necklace"
        technique: str = "handmade"
    h = MH(J1042, [{"name": "melting", "actual_date": "2026-11-21"}, {"name": "setting", "actual_date": "2026-11-27"},
                   {"name": "polishing", "actual_date": None}])
    steps = R.step_history([h])
    assert [(s.milestone_name, s.days) for s in steps] == [("setting", 6)]


def test_router_uses_real_finegold_for_the_golden_numbers():
    pytest.importorskip("finegold")
    assert R.loss_bp(91600, 87203 + 1374) == 330
    assert R.loss_bp(91600, 95000) == 0  # a gain is judged as zero loss
