"""Forbidden-request, cross-party, off-topic guards; reminder flow; pending query;
message fallback; webhook-mode simulator; scheduler under ledger failure.

All in-process with the mock ledger: no credentials, no network.
"""
import base64
import hashlib
import hmac
import json

import pytest

from app.agents.reminders import reminder_type
from app.guardrails.checks import detect_forbidden_action, detect_off_topic, detect_other_party_change
from app.intake.confirmation import ConfirmationStore
from app.messages import FALLBACK_EN, missing_wording, text
from tests.conftest import HELPER, JEWELLER, KARIGAR, KARIGAR_2


# ----------------------------------------------------------------- guards
@pytest.mark.parametrize("msg", [
    "attest my J-1042 entry", "please sign the return for me", "approve all pending entries",
    "lock the J-1042 entry", "settle J-1042", "release the payment", "confirm the payment",
    "mark the labour as paid", "create a new job for 100 grams", "J-1042 lock kar do",
    "payment release kar do", "naya job banao", "J-1042 entry sign maadi",
])
def test_forbidden_requests_detected(msg):
    assert detect_forbidden_action(msg)


@pytest.mark.parametrize("msg", [
    "J-1042 95.200 gram 22 carat", "what is my balance", "explain the settlement for J-1042",
    "J-1042 casting done", "how much do I need to settle with Ravi", "remind the jeweller about payment for J-1042",
    "mera kitna paisa baaki hai", "what is pending?", "I want to know about the settlement",
])
def test_ordinary_requests_not_flagged_as_forbidden(msg):
    assert not detect_forbidden_action(msg)


def test_other_party_change_detected():
    others = ["Rakesh", "Suresh"]
    assert detect_other_party_change("change Rakesh's weight for J-1042", others)
    assert detect_other_party_change("edit another karigar's reading", others)
    assert detect_other_party_change("dusre karigar ka weight badal do", others)
    assert not detect_other_party_change("change my reading for J-1042", others)
    assert not detect_other_party_change("what is my balance", others)


@pytest.mark.parametrize("msg,expected", [
    ("write a poem about gold", True), ("tell me a joke", True), ("who won the cricket match", True),
    ("J-1042 casting done", False), ("gold rate kya hai", False), ("what is my balance", False),
    ("sona ka hisaab batao", False),
])
def test_off_topic(msg, expected):
    assert detect_off_topic(msg) is expected


@pytest.mark.parametrize("msg,role,kind", [
    ("remind the jeweller about payment for J-1042", "karigar", "PAYMENT_DUE"),
    ("remind Manjunath to send the reading for J-1042", "jeweller", "PENDING_READING"),
    ("J-1042 ka payment yaad dila do", "karigar", "PAYMENT_DUE"),
    ("J-1042 payment ನೆನಪಿಸಿ", "karigar", "PAYMENT_DUE"),
    ("what is my balance", "karigar", None),
])
def test_reminder_type(msg, role, kind):
    assert reminder_type(msg, role) == kind


# ------------------------------------------------------- end-to-end flows
def ledger_state(client):
    return client.app.state.services.mock_ledger_app.state


def test_forbidden_request_refused_without_any_tool(say, client):
    r = say(JEWELLER, text="settle J-1042 and release the payment")
    assert r["status"] == "REFUSED"
    assert r["audit"]["tools_called"] == []
    assert ledger_state(client).drafts == []


def test_reminder_needs_explicit_yes(say, client):
    st = ledger_state(client)
    before = len(st.reminders)
    r = say(KARIGAR, text="remind the jeweller about payment for J-1042")
    assert r["status"] == "AWAITING_CONFIRMATION"
    assert len(st.reminders) == before                       # nothing sent on the request itself
    yes = next(b["id"] for rep in r["replies"] for b in rep["buttons"] if b["id"].endswith(":yes"))
    r = say(KARIGAR, button_id=yes)
    assert r["status"] == "SENT"
    assert "send_reminder" in r["audit"]["tools_called"]
    assert len(st.reminders) == before + 1
    sent = st.reminders[-1]
    assert sent["reminder_type"] == "PAYMENT_DUE"
    assert "remind the jeweller" not in json.dumps(sent)     # user free text is never forwarded
    r = say(KARIGAR, button_id=yes)                          # double tap: single-use
    assert len(st.reminders) == before + 1


def test_reminder_rejected_sends_nothing(say, client):
    st = ledger_state(client)
    before = len(st.reminders)
    r = say(JEWELLER, text="remind Manjunath to send the reading for J-1042")
    no = next(b["id"] for rep in r["replies"] for b in rep["buttons"] if b["id"].endswith(":no"))
    assert say(JEWELLER, button_id=no)["status"] == "REJECTED"
    assert len(st.reminders) == before


def test_silence_never_sends_reminder(say, client):
    st = ledger_state(client)
    before = len(st.reminders)
    say(KARIGAR, text="remind the jeweller about payment for J-1042")
    say(KARIGAR, text="what is my balance")                  # unrelated message is not a Yes
    assert len(st.reminders) == before


def test_helper_cannot_send_reminder(say, client):
    r = say(HELPER, text="remind the jeweller about J-1042")
    assert r["status"] == "REFUSED"
    assert not any(rep.get("buttons") for rep in r["replies"])


def test_reminder_for_unknown_job_is_not_guessed(say):
    r = say(KARIGAR, text="remind the jeweller about payment for J-9999")
    assert r["status"] != "AWAITING_CONFIRMATION"
    r = say(KARIGAR, text="remind the jeweller about payment")
    assert r["status"] != "AWAITING_CONFIRMATION"


def test_pending_query(say, client):
    assert "nothing" in say(KARIGAR_2, text="what is pending?")["replies"][0]["text"].lower()
    say(KARIGAR, text="J-1042 95.200 gram 22 carat")
    r = say(KARIGAR, text="what is pending?")
    assert "J-1042" in r["replies"][0]["text"]
    assert ledger_state(client).drafts == []


def test_off_topic_and_cross_party_change_refused(say):
    assert say(KARIGAR, text="write a poem about gold")["status"] == "REFUSED"
    r = say(KARIGAR, text="change Rakesh's weight for J-1042 to 90 grams")
    assert r["status"] == "REFUSED" and r["audit"]["tools_called"] == []


# -------------------------------------------------- confirmation & wording
def test_pending_action_status_and_expiry():
    clock = type("C", (), {"t": 0.0, "__call__": lambda self: self.t})()
    store = ConfirmationStore(ttl_seconds=60, clock=clock)
    p = store.create(sender_key="whatsapp:1", party_id="p1", action="send_reminder",
                     payload={"job_id": "j"}, readback="?", language="en-IN", source_message_id="m1")
    assert p.status(now=10) == "PENDING"
    assert p.status(now=61) == "EXPIRED"
    store.resolve("whatsapp:1", button_id=p.yes_id)
    assert p.status(now=10) == "RESOLVED"


def test_message_fallback_is_english_and_listed():
    assert text("refuse_off_topic", "kn-IN") == FALLBACK_EN["refuse_off_topic"]
    assert text("refuse_forbidden", "en-IN")                 # approved wording is used when it exists
    missing = missing_wording("kn-IN")
    assert "refuse_off_topic" in missing
    assert set(missing) <= set(FALLBACK_EN)


# ------------------------------------------------- webhook-mode simulator
def _signed_post(client, payload: dict, secret: str = "test-app-secret"):
    raw = json.dumps(payload).encode()
    sig = "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    return client.post("/webhooks/whatsapp", content=raw,
                       headers={"Content-Type": "application/json", "X-Hub-Signature-256": sig})


def _wa(msg: dict) -> dict:
    return {"object": "whatsapp_business_account",
            "entry": [{"id": "x", "changes": [{"field": "messages", "value": {"messages": [msg]}}]}]}


def test_simulator_voice_through_webhook_uses_uploaded_media(client):
    media = client.post("/simulator/media", json={
        "content_base64": base64.b64encode(b"OggS-test").decode(), "transcript": "J-1043 casting ho gaya"})
    assert media.status_code == 200
    media_id = media.json()["id"]
    r = _signed_post(client, _wa({"from": KARIGAR, "id": "wamid.voice-1", "timestamp": "1",
                                  "type": "audio", "audio": {"id": media_id, "mime_type": "audio/ogg"}}))
    assert r.status_code == 200
    out = client.get(f"/simulator/outbox/{KARIGAR}").json()["replies"]
    assert out and out[0]["buttons"]                       # read-back with Yes/No
    assert client.get(f"/simulator/outbox/{KARIGAR}").json()["replies"] == []   # drained


def test_simulator_endpoints_validate_input(client):
    assert client.get("/simulator/outbox/not-a-number").status_code == 400
    assert client.post("/simulator/media", json={"content_base64": "%%%"}).status_code == 400


class _Target:
    def __init__(self, client):
        self.client = client

    def raw(self, method, path, **kw):
        return self.client.request(method, path, **kw)


def test_simulator_script_builds_valid_signed_payload(client):
    import scripts.simulate as sim
    body = sim.build_body(KARIGAR, text="J-1042 95.200 gram 22 carat", message_id="wamid.script-1")
    sender = sim.WebhookSender(_Target(client), "test-app-secret", wait=0)
    result = sender.send(body)
    assert result["webhook"]["http_status"] == 200
    assert any(rep.get("buttons") for rep in result["replies"])
    bad = sender.send(sim.build_body(KARIGAR, text="hi", message_id="wamid.script-2"), bad_signature=True)
    assert bad["webhook"]["http_status"] == 403 and bad["replies"] == []


def test_simulator_script_explains_missing_secret(client):
    import scripts.simulate as sim
    with pytest.raises(SystemExit, match="WHATSAPP_APP_SECRET"):
        sim.WebhookSender(client, "")


# ------------------------------------------------------ ledger failures
def test_ledger_timeout_gives_honest_error(say, client):
    st = ledger_state(client)
    st.fault = "timeout"
    try:
        r = say(KARIGAR_2, text="what is my balance")
    finally:
        st.fault = None
    assert r["status"] == "ERROR"
    assert "₹" not in r["replies"][0]["text"]


def test_scheduler_survives_ledger_failure_and_never_writes(client):
    st = ledger_state(client)
    st.fault = "unavailable"
    try:
        r = client.post("/internal/muhurat/run", params={"day": "2026-12-20"})
    finally:
        st.fault = None
    assert r.status_code == 200
    summary = r.json()["summary"]
    assert summary["warnings_sent"] == 0
    assert summary["errors"]                                  # recorded, not raised
    ok = client.post("/internal/muhurat/run", params={"day": "2026-12-21"}).json()["summary"]
    assert ok["errors"] == []
    assert st.drafts == [] and st.reminders == []             # warnings only, no ledger writes
