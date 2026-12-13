"""Channel normalization, webhook verification, signatures, idempotency, sending."""
import hashlib
import hmac
import json

import httpx
import pytest

from app.channels.base import Button, ChannelName, MessageType
from app.channels.idempotency import DedupStore
from app.channels.simulator import SimulatorChannel
from app.channels.telegram import TelegramChannel, parse_update, verify_secret
from app.channels.whatsapp import WhatsAppChannel, parse_webhook, verify_signature, verify_subscription


def wa_payload(*messages):
    return {"object": "whatsapp_business_account", "entry": [{"id": "1", "changes": [
        {"field": "messages", "value": {"messaging_product": "whatsapp", "messages": list(messages)}}]}]}


def test_verify_subscription():
    assert verify_subscription("subscribe", "tok", "123", "tok") == "123"
    assert verify_subscription("subscribe", "wrong", "123", "tok") is None
    assert verify_subscription("unsubscribe", "tok", "123", "tok") is None
    assert verify_subscription("subscribe", "tok", "123", "") is None   # no token configured: refuse


def test_signature_valid_invalid_and_fail_closed():
    body = b'{"a":1}'
    good = "sha256=" + hmac.new(b"secret", body, hashlib.sha256).hexdigest()
    assert verify_signature(body, good, "secret")
    assert not verify_signature(body + b" ", good, "secret")
    assert not verify_signature(body, "sha256=" + "0" * 64, "secret")
    assert not verify_signature(body, None, "secret")
    assert not verify_signature(body, good, "")          # no secret configured => reject


def test_parse_text_audio_image_button():
    msgs = parse_webhook(wa_payload(
        {"from": "919100000101", "id": "wamid.1", "timestamp": "1765600000", "type": "text",
         "text": {"body": "J-1042 95.2 gram"}},
        {"from": "919100000101", "id": "wamid.2", "timestamp": "1765600001", "type": "audio",
         "audio": {"id": "media-1", "mime_type": "audio/ogg; codecs=opus", "voice": True}},
        {"from": "919100000101", "id": "wamid.3", "timestamp": "1765600002", "type": "image",
         "image": {"id": "media-2", "mime_type": "image/jpeg", "caption": "scale"}},
        {"from": "919100000101", "id": "wamid.4", "timestamp": "1765600003", "type": "interactive",
         "interactive": {"type": "button_reply", "button_reply": {"id": "confirm:x:yes", "title": "Yes"}}},
        {"from": "919100000101", "id": "wamid.5", "timestamp": "1765600004", "type": "sticker", "sticker": {}},
    ))
    assert [m.message_type for m in msgs] == [MessageType.TEXT, MessageType.AUDIO, MessageType.IMAGE,
                                              MessageType.BUTTON_REPLY, MessageType.UNSUPPORTED]
    assert all(m.channel == ChannelName.WHATSAPP and m.sender_id == "919100000101" for m in msgs)
    assert msgs[0].text == "J-1042 95.2 gram"
    assert msgs[1].media.media_id == "media-1"
    assert msgs[2].text == "scale"
    assert msgs[3].button_id == "confirm:x:yes"
    assert msgs[0].dedup_key == "whatsapp:wamid.1"


def test_parse_ignores_statuses_and_malformed():
    status_only = {"object": "whatsapp_business_account", "entry": [{"changes": [
        {"field": "messages", "value": {"statuses": [{"id": "wamid.9", "status": "read"}]}}]}]}
    assert parse_webhook(status_only) == []
    assert parse_webhook({"object": "page"}) == []
    assert parse_webhook(wa_payload({"type": "text"})) == []        # missing id/from: skipped, no crash


def test_telegram_parse_and_secret():
    m = parse_update({"update_id": 1, "message": {"message_id": 5, "date": 1765600000, "chat": {"id": 42},
                                                  "from": {"language_code": "hi"}, "text": "mera hisaab"}})
    assert m.channel == ChannelName.TELEGRAM and m.sender_id == "42" and m.language == "hi-IN"
    v = parse_update({"update_id": 2, "message": {"message_id": 6, "chat": {"id": 42},
                                                  "voice": {"file_id": "f1", "mime_type": "audio/ogg"}}})
    assert v.message_type == MessageType.AUDIO and v.media.media_id == "f1"
    cb = parse_update({"update_id": 3, "callback_query": {"id": "c1", "data": "confirm:t:yes",
                                                          "message": {"chat": {"id": 42}}}})
    assert cb.message_type == MessageType.BUTTON_REPLY and cb.button_id == "confirm:t:yes"
    assert parse_update({"nope": 1}) is None
    assert verify_secret("s", "s") and not verify_secret("x", "s") and not verify_secret(None, "s")
    assert verify_secret(None, "")      # no secret configured


def test_dedup_store():
    d = DedupStore(ttl_seconds=10)
    assert d.first_time("whatsapp:1", now=0)
    assert not d.first_time("whatsapp:1", now=5)
    assert d.first_time("whatsapp:1", now=20)        # after TTL


@pytest.mark.anyio
async def test_simulator_buttons_limit_and_outbox():
    sim = SimulatorChannel()
    with pytest.raises(ValueError):
        await sim.send_buttons("1", "pick", [Button(id=str(i), title="x") for i in range(4)])
    out = await sim.send_buttons("1", "ok?", [Button(id="y", title="Yes")])
    assert out.delivered and sim.drain("1")[0].text == "ok?"


@pytest.mark.anyio
async def test_whatsapp_send_marks_delivered_only_on_api_ack():
    seen = {}

    def handler(request: httpx.Request):
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"messages": [{"id": "wamid.out"}]})

    ch = WhatsAppChannel("TOKEN", "PHONE", client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    out = await ch.send_buttons("9191", "Is this correct?", [Button(id="a", title="Yes"), Button(id="b", title="No")])
    assert out.delivered and out.provider_message_id == "wamid.out"
    assert seen["auth"] == "Bearer TOKEN"
    assert seen["body"]["interactive"]["action"]["buttons"][1]["reply"] == {"id": "b", "title": "No"}

    failing = WhatsAppChannel("T", "P", client=httpx.AsyncClient(
        transport=httpx.MockTransport(lambda r: httpx.Response(400, json={"error": {}}))))
    out = await failing.send_text("9191", "hi")
    assert not out.delivered and out.error == "HTTP 400"


@pytest.mark.anyio
async def test_whatsapp_retries_transient_errors():
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(503)
        return httpx.Response(200, json={"messages": [{"id": "ok"}]})

    ch = WhatsAppChannel("T", "P", client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    assert (await ch.send_text("1", "x")).delivered and calls["n"] == 2


@pytest.mark.anyio
async def test_telegram_send_buttons():
    def handler(request):
        body = json.loads(request.content)
        assert body["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == "confirm:t:yes"
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 7}})

    ch = TelegramChannel("T", client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    out = await ch.send_buttons("42", "ok?", [Button(id="confirm:t:yes", title="Yes")])
    assert out.delivered and out.provider_message_id == "7"
