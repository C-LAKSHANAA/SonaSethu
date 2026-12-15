"""Blind dual capture: the heart of fairness."""

from tests.conftest import AGENT, ABDUL, HELPER, LAKSHMI_OWNER, MANJU, OWNER, job


def _scale(client, h):
    return client.get("/scales", headers=h).json()[0]["scale_id"]  # 1 mg scale


def _read(client, h, j, value, entry_id=None, scale=None, et="ISSUE", purity=916):
    body = {"job_id": j["job_id"], "entry_type": et, "value_mg": value, "stone_count": 0, "stone_mg": 0, "purity_ppt": purity, "source": "TYPED", "scale_id": scale, "evidence_id": None}
    if entry_id:
        body["entry_id"] = entry_id
    return client.post("/captures", json=body, headers=h)


def test_full_issue_flow_two_devices(client, login):
    O, K = login(OWNER), login(MANJU)
    j = job(client, O, "J-1043")
    v = _read(client, O, j, 50000, scale=_scale(client, O)).json()
    assert v["entry_status"] == "DRAFT" and v["my_capture"]["value_mg"] == 50000 and not v["counterparty_submitted"]

    # the karigar sees that the shop has submitted, but NOT the number
    kv = client.get(f"/entries/{v['entry_id']}", headers=K).json()
    assert kv["counterparty_submitted"] is True and kv["my_capture"] is None and kv["agreed"] is None
    assert "50000" not in str(kv)

    kv = _read(client, K, j, 50001, entry_id=v["entry_id"]).json()
    assert kv["entry_status"] == "AWAITING_COUNTERPARTY"
    assert kv["agreed"]["fine_mg"] == 45800 and kv["agreed"]["net_mg"] == 50000  # computed by the ledger, never "computed later"

    client.post("/attestations", json={"subject_type": "ENTRY", "subject_id": v["entry_id"]}, headers=O)
    done = client.post("/attestations", json={"subject_type": "ENTRY", "subject_id": v["entry_id"]}, headers=K).json()
    assert done["entry_status"] == "LOCKED"
    assert job(client, O, "J-1043")["job_status"] == "ISSUED"
    ver = client.get(f"/entries/{v['entry_id']}/verify").json()
    assert ver["chain_ok"] is True and len(ver["entry_hash"]) == 64


def test_unauthenticated_cannot_read_entries(client, login):
    O = login(OWNER)
    j = job(client, O, "J-1043")
    v = _read(client, O, j, 50000, scale=_scale(client, O)).json()
    assert client.get(f"/entries/{v['entry_id']}").status_code == 401


def test_other_shop_cannot_see_entry_or_job(client, login):
    O, L = login(OWNER), login(LAKSHMI_OWNER)
    j = job(client, O, "J-1043")
    v = _read(client, O, j, 50000, scale=_scale(client, O)).json()
    assert client.get(f"/entries/{v['entry_id']}", headers=L).status_code == 404
    assert client.get(f"/jobs/{j['job_id']}", headers=L).status_code == 404


def test_one_person_cannot_complete_both_readings(client, login):
    O = login(OWNER)
    j = job(client, O, "J-1043")
    v = _read(client, O, j, 50000, scale=_scale(client, O)).json()
    r = _read(client, O, j, 50000, entry_id=v["entry_id"], scale=_scale(client, O))
    assert r.status_code == 409 and r.json()["error"]["code"] == "ALREADY_CAPTURED"


def test_tolerance_is_two_scale_steps_and_mismatch_is_kept(client, login):
    O, K = login(OWNER), login(MANJU)
    j = job(client, O, "J-1043")
    v = _read(client, O, j, 50000, scale=_scale(client, O)).json()
    kv = _read(client, K, j, 49997, entry_id=v["entry_id"]).json()  # 3 mg off on a 1 mg scale
    assert kv["entry_status"] == "MISMATCH" and kv["difference_mg"] == 3 and kv["agreed"] is None
    # re-weigh: the latest readings decide, and round 1 stays in history
    _read(client, O, j, 50000, entry_id=v["entry_id"], scale=_scale(client, O))
    kv = _read(client, K, j, 50002, entry_id=v["entry_id"]).json()
    assert kv["entry_status"] == "AWAITING_COUNTERPARTY"
    assert kv["history"] == [{"round": 1, "outcome": "MISMATCH", "difference_mg": 3}]


def test_purity_disagreement_is_a_mismatch(client, login):
    O, K = login(OWNER), login(MANJU)
    j = job(client, O, "J-1043")
    v = _read(client, O, j, 50000, scale=_scale(client, O)).json()
    assert _read(client, K, j, 50000, entry_id=v["entry_id"], purity=750).json()["entry_status"] == "MISMATCH"


def test_karigar_cannot_start_and_agent_cannot_capture_or_sign(client, login):
    O, K, A = login(OWNER), login(MANJU), login(AGENT)
    j = job(client, O, "J-1043")
    assert _read(client, K, j, 50000).json()["error"]["code"] == "NOT_STARTED"
    assert _read(client, A, j, 50000, scale=_scale(client, O)).status_code == 403
    v = _read(client, O, j, 50000, scale=_scale(client, O)).json()
    _read(client, K, j, 50000, entry_id=v["entry_id"])
    assert client.post("/attestations", json={"subject_type": "ENTRY", "subject_id": v["entry_id"]}, headers=A).status_code == 403


def test_helper_records_but_karigar_signs(client, login):
    O, H, K = login(OWNER), login(HELPER), login(MANJU)
    j = job(client, O, "J-1043")
    v = _read(client, O, j, 50000, scale=_scale(client, O)).json()
    assert _read(client, H, j, 50000, entry_id=v["entry_id"]).json()["entry_status"] == "AWAITING_COUNTERPARTY"
    assert client.post("/attestations", json={"subject_type": "ENTRY", "subject_id": v["entry_id"]}, headers=H).status_code == 403
    assert client.post("/attestations", json={"subject_type": "ENTRY", "subject_id": v["entry_id"]}, headers=K).status_code == 200


def test_another_karigar_cannot_touch_the_job(client, login):
    O, X = login(OWNER), login(ABDUL)
    j = job(client, O, "J-1043")
    v = _read(client, O, j, 50000, scale=_scale(client, O)).json()
    assert _read(client, X, j, 50000, entry_id=v["entry_id"]).status_code == 404


def test_no_reset_endpoint_exists(client, login):
    O = login(OWNER)
    j = job(client, O, "J-1043")
    v = _read(client, O, j, 50000, scale=_scale(client, O)).json()
    assert client.post(f"/captures/entries/{v['entry_id']}/reset").status_code in (404, 405)


def test_return_needs_issue_first_and_full_return_flow(client, login):
    O, K = login(OWNER), login(MANJU)
    j = job(client, O, "J-1043")
    assert _read(client, O, j, 40000, scale=_scale(client, O), et="RETURN_PIECE").json()["error"]["code"] == "WRONG_STAGE"
    s = _scale(client, O)
    for et, val in [("ISSUE", 50000), ("RETURN_PIECE", 48200), ("RETURN_SCRAP", 600)]:
        v = _read(client, O, j, val, scale=s, et=et).json()
        _read(client, K, j, val, entry_id=v["entry_id"], et=et)
        for h in (O, K):
            client.post("/attestations", json={"subject_type": "ENTRY", "subject_id": v["entry_id"]}, headers=h)
    assert job(client, O, "J-1043")["job_status"] == "RETURNED"


def test_floats_rejected(client, login):
    O = login(OWNER)
    j = job(client, O, "J-1043")
    r = client.post("/captures", headers=O, json={"job_id": j["job_id"], "entry_type": "ISSUE", "value_mg": 50000.5, "purity_ppt": 916, "source": "TYPED", "scale_id": _scale(client, O)})
    assert r.status_code == 422


def test_locked_entries_cannot_change(client):
    import pytest
    from sqlalchemy import select

    from app.db import SessionLocal
    from app.models import AppendOnlyViolation, LedgerEntry

    with SessionLocal() as db:
        e = db.scalar(select(LedgerEntry).where(LedgerEntry.status == "LOCKED"))
        e.agreed = {**e.agreed, "gross_mg": 1}
        with pytest.raises(AppendOnlyViolation):
            db.commit()
