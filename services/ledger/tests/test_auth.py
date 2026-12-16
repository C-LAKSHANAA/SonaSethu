from app.auth import normalise_phone
from app.db import SessionLocal
from app.models import OtpCode
from tests.conftest import MANJU, OWNER


def test_demo_code_only_for_demo_numbers(client):
    r = client.post("/auth/verify", json={"phone": OWNER, "code": "000000"})
    assert r.status_code == 401 and r.json()["error"]["code"] == "INVALID_CODE"


def test_unknown_number_gets_same_answer_and_no_login(client):
    assert client.post("/auth/request-code", json={"phone": "9876500000"}).json() == {"status": "code_sent", "demo_code": False}
    assert client.post("/auth/verify", json={"phone": "9876500000", "code": "123456"}).status_code == 401


def test_real_otp_locks_after_five_wrong_tries(client, monkeypatch):
    sent = {}
    monkeypatch.setattr("app.auth.send_otp", lambda phone, code, lang: sent.update(code=code))
    r = client.post("/signup/shop", json={"shop_name": "New Gold House", "owner_name": "Anita", "phone": "9123456780"})
    assert r.status_code == 200
    for _ in range(5):
        assert client.post("/auth/verify", json={"phone": "9123456780", "code": "999999" if sent["code"] != "999999" else "111111"}).status_code == 401
    # even the right code no longer works: the code is burnt
    assert client.post("/auth/verify", json={"phone": "9123456780", "code": sent["code"]}).status_code == 401


def test_real_otp_signup_then_login(client, monkeypatch):
    sent = {}
    monkeypatch.setattr("app.auth.send_otp", lambda phone, code, lang: sent.update(code=code))
    client.post("/signup/shop", json={"shop_name": "New Gold House", "owner_name": "Anita", "phone": "9123456780"})
    r = client.post("/auth/verify", json={"phone": "9123456780", "code": sent["code"]})
    assert r.status_code == 200
    with SessionLocal() as db:
        assert db.query(OtpCode).filter_by(phone=normalise_phone("9123456780")).first().code_hash != sent["code"]  # hashed at rest
    me = client.get("/me", headers={"Authorization": "Bearer " + r.json()["token"]}).json()
    assert me["role"] == "jeweller_owner" and me["shop"]["name"] == "New Gold House"


def test_otp_request_rate_limited(client, monkeypatch):
    monkeypatch.setattr("app.auth.send_otp", lambda *a: None)
    client.post("/signup/shop", json={"shop_name": "Rate House", "owner_name": "Rani", "phone": "9123456781"})
    codes = [client.post("/auth/request-code", json={"phone": "9123456781"}).status_code for _ in range(6)]
    assert 429 in codes


def test_tampered_token_rejected(client, login):
    h = login(MANJU)
    bad = {"Authorization": h["Authorization"][:-3] + "abc"}
    assert client.get("/jobs", headers=bad).status_code == 401
    assert client.get("/jobs").status_code == 401


def test_errors_use_contract_shape(client):
    body = client.get("/jobs").json()
    assert set(body["error"]) == {"code", "message", "details"}


def test_demo_deployment_lets_a_new_shop_log_in_with_the_demo_code(client, monkeypatch):
    import dataclasses

    from app import routes

    monkeypatch.setattr(routes, "settings", dataclasses.replace(routes.settings, demo_open_signup=True))
    r = client.post("/signup/shop", json={"shop_name": "Kalyan Test", "owner_name": "Suresh", "phone": "9988776655"})
    assert r.status_code == 200 and r.json()["demo_code"] is True
    assert client.post("/auth/verify", json={"phone": "9988776655", "code": "123456"}).status_code == 200
    headers = {"Authorization": "Bearer " + client.post("/auth/verify", json={"phone": "9988776655", "code": "123456"}).json()["token"]}
    assert client.get("/me/account", headers=headers).json()["pending"] == []


def test_real_deployment_never_accepts_the_demo_code_for_new_shops(client):
    r = client.post("/signup/shop", json={"shop_name": "Kalyan Test", "owner_name": "Suresh", "phone": "9988776655"})
    assert r.json()["demo_code"] is False
    assert client.post("/auth/verify", json={"phone": "9988776655", "code": "123456"}).status_code == 401
