"""Role boundaries (plan Task 6): the karigar sees all his jobs; a jeweller sees only his own; the agent
token can read and draft but never sign; nobody signs for the other side."""
from __future__ import annotations

import pytest

from .conftest import headers

RATE = 1325000


def _draft(stack, people):
    stack.require("A", "POST /settlements/draft", "POST /settlements/{id}/attest")
    r = stack.ledger.post("/settlements/draft", headers=headers(stack, people["ravi"]),
                          json={"job_id": stack.job("J-1042")["id"], "gold_rate_paise_per_g": RATE})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _attest(stack, person, sid, side, option="DEDUCT_AT_RATE"):
    return stack.ledger.post(f"/settlements/{sid}/attest", headers=headers(stack, person),
                             json={"settlement_option": option, "attesting_party": side})


# ------------------------------------------------------------------ signing


def test_agent_token_cannot_sign(stack, people):
    sid = _draft(stack, people)
    for side in ("JEWELLER", "KARIGAR"):
        r = _attest(stack, people["agent"], sid, side)
        assert r.status_code == 403, f"agent signed as {side}: {r.status_code} {r.text[:200]}"


def test_agent_token_cannot_draft_a_settlement(stack, people):
    stack.require("A", "POST /settlements/draft")
    r = stack.ledger.post("/settlements/draft", headers=headers(stack, people["agent"]),
                          json={"job_id": stack.job("J-1042")["id"], "gold_rate_paise_per_g": RATE})
    assert r.status_code == 403


def test_agent_token_cannot_sign_an_entry(stack, people):
    stack.require("A", "POST /attestations")
    r = stack.ledger.post("/attestations", headers=headers(stack, people["agent"]), json={"entry_id": stack.new_id()})
    assert r.status_code == 403


def test_jeweller_cannot_also_sign_as_the_karigar(stack, people):
    """One person signing both sides would make 'both signed' meaningless."""
    sid = _draft(stack, people)
    assert _attest(stack, people["ravi"], sid, "JEWELLER").status_code == 200
    r = _attest(stack, people["ravi"], sid, "KARIGAR")
    assert r.status_code == 403, (f"a jeweller login signed as the karigar too: {r.status_code}, "
                                  f"status now {r.json().get('status') if r.status_code == 200 else '-'}")


def test_karigar_cannot_sign_as_the_jeweller(stack, people):
    sid = _draft(stack, people)
    r = _attest(stack, people["manju"], sid, "JEWELLER")
    assert r.status_code == 403, f"a karigar login signed as the jeweller: {r.status_code}"


def test_karigar_cannot_draft_a_settlement(stack, people):
    stack.require("A", "POST /settlements/draft")
    r = stack.ledger.post("/settlements/draft", headers=headers(stack, people["manju"]),
                          json={"job_id": stack.job("J-1042")["id"], "gold_rate_paise_per_g": RATE})
    assert r.status_code == 403


def test_a_jeweller_cannot_sign_another_jewellers_settlement(stack, people):
    sid = _draft(stack, people)  # Ravi's job J-1042
    r = _attest(stack, people["lakshmi"], sid, "JEWELLER")
    assert r.status_code in (403, 404), f"another jeweller signed Ravi's settlement: {r.status_code}"


def test_no_login_no_access(stack, people):
    stack.require("A", "POST /settlements/draft")
    r = stack.ledger.post("/settlements/draft", json={"job_id": stack.job("J-1042")["id"], "gold_rate_paise_per_g": RATE})
    assert r.status_code == 401


# ------------------------------------------------------------------ who sees which jobs


@pytest.fixture
def two_jewellers_jobs(stack, people):
    """Ravi and Lakshmi each give Manjunath a job (contract body plus karigar_id, D-001 G02)."""
    stack.require("A", "POST /jobs", "GET /jobs", "GET /jobs/{id}")
    made = {}
    for who in ("ravi", "lakshmi"):
        r = stack.ledger.post("/jobs", headers=headers(stack, people[who]), json={
            "design_category": "ring", "design_description": f"e2e ring for {who}", "occasion_date": "2027-03-01",
            "karigar_id": people["manju"]["id"], "technique": "cast", "due_date": "2027-02-20",
            "allowed_wastage_bp": 150, "labour_rate_paise_per_g": 40000})
        assert r.status_code == 201, f"{who}: {r.status_code} {r.text[:300]}"
        made[who] = r.json()["id"]
    return made


def _ids(stack, person) -> set[str]:
    r = stack.ledger.get("/jobs", headers=headers(stack, person))
    assert r.status_code == 200, r.text
    return {j["id"] for j in r.json()}


def test_karigar_sees_his_jobs_from_every_jeweller(stack, people, two_jewellers_jobs):
    assert set(two_jewellers_jobs.values()) <= _ids(stack, people["manju"])


def test_jeweller_sees_only_his_own_jobs(stack, people, two_jewellers_jobs):
    ravi = _ids(stack, people["ravi"])
    assert two_jewellers_jobs["ravi"] in ravi and two_jewellers_jobs["lakshmi"] not in ravi
    r = stack.ledger.get(f"/jobs/{two_jewellers_jobs['lakshmi']}", headers=headers(stack, people["ravi"]))
    assert r.status_code in (403, 404), f"Ravi opened Lakshmi's job: {r.status_code}"


def test_jeweller_cannot_read_another_jewellers_capacity_detail(stack, people):
    stack.require("D wiring (A: include the analytics router, D-002)", "GET /analytics/capacity/{karigar_id}")
    r = stack.ledger.get(f"/analytics/capacity/{people['manju']['id']}", headers=headers(stack, people["ravi"]))
    if r.status_code == 200:
        assert set(r.json()) == {"level"}, "a jeweller must see the coarse level only"
    else:
        assert r.status_code in (403, 409)
