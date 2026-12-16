"""Settlement: both sign the same thing, the token decides who signs, the maths is finegold's."""

from tests.conftest import AGENT, ABDUL, COUNTER, MANJU, OWNER, job


def _st(client, h):
    return job(client, h, "J-1042")["settlement_id"]


def test_golden_settlement_numbers(client, login):
    s = client.get(f"/settlements/{_st(client, login(OWNER))}", headers=login(MANJU)).json()
    assert (s["issued_fine_mg"], s["piece_fine_mg"], s["scrap_fine_mg"]) == (91600, 87203, 1374)
    assert (s["actual_loss_mg"], s["allowed_wastage_mg"], s["excess_mg"]) == (3023, 2748, 275)
    assert s["labour_earned_paise"] == 4284000 and s["effective_earnings_paise"] == 3919625 and s["wastage_margin_mg"] == -275
    assert {"option": "DEDUCT_AT_RATE", "amount_paise": 364375} in s["options"]


def test_jeweller_cannot_sign_as_karigar(client, login):
    O = login(OWNER)
    sid = _st(client, O)
    r = client.post(f"/settlements/{sid}/attest", json={"settlement_option": "CARRY_FORWARD", "attesting_party": "KARIGAR"}, headers=O)
    assert r.status_code == 403
    # and signing twice from the shop side never counts as both
    assert client.post(f"/settlements/{sid}/attest", json={"settlement_option": "CARRY_FORWARD"}, headers=O).json()["status"] == "SIGNED_ONE"
    assert client.post(f"/settlements/{sid}/attest", json={"settlement_option": "CARRY_FORWARD"}, headers=login(COUNTER)).status_code == 409


def test_second_signer_must_sign_same_option(client, login):
    O, K = login(OWNER), login(MANJU)
    sid = _st(client, O)
    assert client.post(f"/settlements/{sid}/attest", json={"settlement_option": "CARRY_FORWARD"}, headers=K).json()["status"] == "SIGNED_ONE"
    r = client.post(f"/settlements/{sid}/attest", json={"settlement_option": "DEDUCT_AT_RATE"}, headers=O)
    assert r.status_code == 409 and r.json()["error"]["code"] == "OPTION_MISMATCH"
    assert client.post(f"/settlements/{sid}/attest", json={}, headers=O).json()["status"] == "SIGNED_BOTH"
    s = client.get(f"/settlements/{sid}", headers=O).json()
    assert s["settlement_option"] == "CARRY_FORWARD" and {x["option"] for x in s["signatures"]} == {"CARRY_FORWARD"}


def test_option_required_when_there_is_an_excess(client, login):
    r = client.post(f"/settlements/{_st(client, login(OWNER))}/attest", json={}, headers=login(MANJU))
    assert r.status_code == 422


def test_agent_drafts_but_never_signs_or_pays(client, login):
    A, O = login(AGENT), login(OWNER)
    j = job(client, O, "J-1044")
    s = client.post("/settlements/draft", json={"job_id": j["job_id"], "gold_rate_paise_per_g": 1325000, "gold_rate_source": "IBJA"}, headers=A).json()
    assert s["drafted_by_agent"] is True and s["excess_mg"] == 275
    assert client.post(f"/settlements/{s['id']}/attest", json={"settlement_option": "CARRY_FORWARD"}, headers=A).status_code == 403
    assert client.post("/payments/upi-request", json={"settlement_id": s["id"]}, headers=A).status_code == 403


def test_rate_needs_source_and_integer(client, login):
    O = login(OWNER)
    j = job(client, O, "J-1044")
    assert client.post("/settlements/draft", json={"job_id": j["job_id"], "gold_rate_paise_per_g": 1325000, "gold_rate_source": " "}, headers=O).status_code == 422
    assert client.post("/settlements/draft", json={"job_id": j["job_id"], "gold_rate_paise_per_g": 13250.5, "gold_rate_source": "x"}, headers=O).status_code == 422


def test_pay_flow_and_khata(client, login):
    O, K = login(OWNER), login(MANJU)
    sid = _st(client, O)
    client.post(f"/settlements/{sid}/attest", json={"settlement_option": "DEDUCT_AT_RATE"}, headers=K)
    client.post(f"/settlements/{sid}/attest", json={}, headers=O)
    p = client.post("/payments/upi-request", json={"settlement_id": sid}, headers=O).json()
    assert p["amount_paise"] == 3919625 and "am=39196.25" in p["upi_uri"] and "pa=manjunath-demo@upi" in p["upi_uri"]
    acc = client.get("/me/account", headers=K).json()
    ravi = next(j for j in acc["jewellers"] if j["jeweller_name"] == "Ravi Jewellers")
    assert ravi["money_balance_paise"] == 3919625 and ravi["metal_balance_fine_mg"] == 0  # deducted: owes no metal
    assert any(x["kind"] == "PAYMENT_CONFIRM" for x in acc["pending"])
    assert client.post(f"/payments/{p['payment_id']}/confirm", headers=O).status_code == 403
    assert client.post(f"/payments/{p['payment_id']}/confirm", headers=K).json()["status"] == "CONFIRMED"
    ravi = next(j for j in client.get("/me/account", headers=K).json()["jewellers"] if j["jeweller_name"] == "Ravi Jewellers")
    assert ravi["money_balance_paise"] == 0


def test_khata_before_settlement_shows_only_the_excess(client, login):
    acc = client.get("/me/account", headers=login(MANJU)).json()
    ravi = next(j for j in acc["jewellers"] if j["jeweller_name"] == "Ravi Jewellers")
    assert ravi["metal_balance_fine_mg"] == -275  # not "holding 3.023 g": the allowance covers 2.748 g


def test_other_karigar_cannot_see_settlement(client, login):
    assert client.get(f"/settlements/{_st(client, login(OWNER))}", headers=login(ABDUL)).status_code == 404


def test_dispute_freezes_settlement(client, login):
    O, K = login(OWNER), login(MANJU)
    j = job(client, O, "J-1042")
    client.post("/disputes", json={"subject_type": "SETTLEMENT", "subject_id": j["settlement_id"], "job_id": j["job_id"], "note": "My scale said 95.25"}, headers=K)
    r = client.post(f"/settlements/{j['settlement_id']}/attest", json={"settlement_option": "CARRY_FORWARD"}, headers=O)
    assert r.status_code == 409 and r.json()["error"]["code"] == "DISPUTED"


def test_jeweller_sees_only_what_the_shop_can_act_on(client, login):
    O = login(OWNER)
    r = client.get("/me/account", headers=O)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["shop"]["name"] == "Ravi Jewellers"
    kinds = {(p["job_ref"], p["kind"]) for p in body["pending"]}
    assert ("J-1044", "SETTLEMENT_DRAFT") in kinds  # returned, not yet worked out
    assert not any(k in ("MILESTONE_CONFIRM", "PAYMENT_CONFIRM") for _, k in kinds)  # the karigar's to confirm


def test_new_job_numbers_follow_the_shops_highest(client, login):
    O = login(OWNER)
    karigar = client.get("/karigars", headers=O).json()[0]["party_id"]
    body = {"customer_name": "Priya S.", "design": "Jhumka pair", "category": "earrings", "occasion_date": "2027-04-10",
            "karigar_id": karigar, "terms": {"allowed_wastage_bp": 300, "labour_rate_paise_per_g": 45000}}
    r = client.post("/jobs", json=body, headers=O)
    assert r.status_code in (200, 201), r.text
    refs = [j["job_ref"] for j in client.get("/jobs", headers=O).json()]
    new = r.json()["job_ref"]
    assert int(new.split("-")[1]) == max(int(x.split("-")[1]) for x in refs if x != new) + 1
