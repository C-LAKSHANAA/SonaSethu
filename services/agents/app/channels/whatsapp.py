"""Meta WhatsApp Cloud API adapter.

Inbound: webhook verification (GET), signature check on X-Hub-Signature-256
(HMAC-SHA256 of the raw body with the app secret), and normalization of text,
audio, image and interactive button-reply messages.
Outbound: Graph API ``/{phone_id}/messages`` and ``/{phone_id}/media``.
"""
from __future__ import annotations

import hashlib
import hmac
import logging
from datetime import datetime, timezone
from typing import Any

import httpx

from .base import (Button, Channel, ChannelError, ChannelName, InboundMessage, MediaRef,
                   MessageType, OutboundMessage)
from .http_retry import request_with_retry

log = logging.getLogger(__name__)

GRAPH_BASE = "https://graph.facebook.com"
INTERACTIVE_BODY_LIMIT = 1024
TEXT_LIMIT = 4096


def verify_subscription(mode: str | None, token: str | None, challenge: str | None,
                        expected_token: str) -> str | None:
    """GET webhook handshake. Returns the challenge to echo, or None to refuse."""
    if not expected_token or mode != "subscribe" or token is None or challenge is None:
        return None
    if not hmac.compare_digest(token.encode(), expected_token.encode()):
        return None
    return challenge


def verify_signature(raw_body: bytes, signature_header: str | None, app_secret: str) -> bool:
    """Validate Meta's ``X-Hub-Signature-256: sha256=<hex>`` header.

    Fails closed: no secret configured or no header means *invalid*.
    """
    if not app_secret or not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header.removeprefix("sha256="))


def _ts(value: Any) -> datetime:
    try:
        return datetime.fromtimestamp(int(value), tz=timezone.utc)
    except (TypeError, ValueError):
        return datetime.now(timezone.utc)


def parse_webhook(payload: dict[str, Any]) -> list[InboundMessage]:
    """Convert a Cloud API webhook payload into normalized messages.

    Status callbacks (sent/delivered/read) are ignored. Unknown message types
    become ``UNSUPPORTED`` so the bot can reply politely instead of crashing.
    """
    out: list[InboundMessage] = []
    if not isinstance(payload, dict) or payload.get("object") != "whatsapp_business_account":
        return out
    for entry in payload.get("entry") or []:
        for change in entry.get("changes") or []:
            if change.get("field") != "messages":
                continue
            value = change.get("value") or {}
            for msg in value.get("messages") or []:
                try:
                    out.append(_normalize(msg))
                except (KeyError, ValueError, TypeError) as exc:
                    log.warning("skipping malformed WhatsApp message: %s", type(exc).__name__)
    return out


def _normalize(msg: dict[str, Any]) -> InboundMessage:
    mtype = msg.get("type")
    common = dict(
        message_id=str(msg["id"]),
        channel=ChannelName.WHATSAPP,
        sender_id=str(msg["from"]),
        timestamp=_ts(msg.get("timestamp")),
    )
    if mtype == "text":
        return InboundMessage(**common, message_type=MessageType.TEXT,
                              text=str((msg.get("text") or {}).get("body", ""))[:TEXT_LIMIT])
    if mtype == "audio":
        audio = msg["audio"]
        return InboundMessage(**common, message_type=MessageType.AUDIO,
                              media=MediaRef(media_id=str(audio["id"]), mime_type=audio.get("mime_type")))
    if mtype == "image":
        image = msg["image"]
        return InboundMessage(**common, message_type=MessageType.IMAGE, text=image.get("caption"),
                              media=MediaRef(media_id=str(image["id"]), mime_type=image.get("mime_type")))
    if mtype == "interactive":
        inter = msg.get("interactive") or {}
        reply = inter.get("button_reply") or inter.get("list_reply")
        if reply:
            return InboundMessage(**common, message_type=MessageType.BUTTON_REPLY,
                                  button_id=str(reply["id"]), button_title=str(reply.get("title", ""))[:64])
    if mtype == "button":  # quick-reply button on a template message
        button = msg.get("button") or {}
        return InboundMessage(**common, message_type=MessageType.BUTTON_REPLY,
                              button_id=str(button.get("payload", "")) or None,
                              button_title=str(button.get("text", ""))[:64])
    return InboundMessage(**common, message_type=MessageType.UNSUPPORTED)


class WhatsAppChannel(Channel):
    name = ChannelName.WHATSAPP

    def __init__(self, token: str, phone_id: str, graph_version: str = "v21.0",
                 client: httpx.AsyncClient | None = None, timeout: float = 10.0) -> None:
        self._token = token
        self._phone_id = phone_id
        self._base = f"{GRAPH_BASE}/{graph_version}"
        self._client = client or httpx.AsyncClient(timeout=timeout)

    @property
    def _auth(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._token}"}

    async def _post_message(self, recipient_id: str, body: dict[str, Any], kind: str,
                            text: str | None = None, buttons: list[Button] | None = None,
                            filename: str | None = None) -> OutboundMessage:
        payload = {"messaging_product": "whatsapp", "recipient_type": "individual", "to": recipient_id, **body}
        record = OutboundMessage(kind=kind, recipient_id=recipient_id, text=text,
                                 buttons=buttons or [], filename=filename)
        try:
            resp = await request_with_retry(
                lambda: self._client.post(f"{self._base}/{self._phone_id}/messages", json=payload, headers=self._auth),
                what="whatsapp send")
        except httpx.HTTPError as exc:
            record.error = f"transport error: {type(exc).__name__}"
            return record
        if resp.status_code >= 400:
            record.error = f"HTTP {resp.status_code}"
            log.warning("WhatsApp send failed: HTTP %s", resp.status_code)
            return record
        try:
            ids = resp.json().get("messages") or []
            record.provider_message_id = ids[0]["id"] if ids else None
        except (ValueError, KeyError, IndexError):
            pass
        # Only an API-acknowledged message id counts as delivered to WhatsApp.
        record.delivered = record.provider_message_id is not None
        return record

    async def send_text(self, recipient_id: str, text: str) -> OutboundMessage:
        text = text[:TEXT_LIMIT]
        return await self._post_message(recipient_id, {"type": "text", "text": {"body": text}}, "text", text=text)

    async def send_buttons(self, recipient_id: str, text: str, buttons: list[Button]) -> OutboundMessage:
        self.check_buttons(buttons)
        body_text = text[:INTERACTIVE_BODY_LIMIT]
        body = {"type": "interactive", "interactive": {
            "type": "button",
            "body": {"text": body_text},
            "action": {"buttons": [{"type": "reply", "reply": {"id": b.id, "title": b.title}} for b in buttons]},
        }}
        return await self._post_message(recipient_id, body, "buttons", text=body_text, buttons=buttons)

    async def _upload(self, content: bytes, filename: str, mime_type: str) -> str:
        resp = await request_with_retry(
            lambda: self._client.post(
                f"{self._base}/{self._phone_id}/media", headers=self._auth,
                data={"messaging_product": "whatsapp", "type": mime_type},
                files={"file": (filename, content, mime_type)}),
            what="whatsapp media upload")
        if resp.status_code >= 400:
            raise ChannelError(f"media upload failed: HTTP {resp.status_code}")
        media_id = resp.json().get("id")
        if not media_id:
            raise ChannelError("media upload returned no id")
        return str(media_id)

    async def send_voice(self, recipient_id: str, audio: bytes, mime_type: str = "audio/ogg") -> OutboundMessage:
        try:
            media_id = await self._upload(audio, "reply.ogg", mime_type)
        except (ChannelError, httpx.HTTPError) as exc:
            return OutboundMessage(kind="voice", recipient_id=recipient_id, error=str(exc))
        return await self._post_message(recipient_id, {"type": "audio", "audio": {"id": media_id}}, "voice")

    async def send_document(self, recipient_id: str, content: bytes, filename: str,
                            mime_type: str = "application/pdf", caption: str | None = None) -> OutboundMessage:
        try:
            media_id = await self._upload(content, filename, mime_type)
        except (ChannelError, httpx.HTTPError) as exc:
            return OutboundMessage(kind="document", recipient_id=recipient_id, filename=filename, error=str(exc))
        doc: dict[str, Any] = {"id": media_id, "filename": filename}
        if caption:
            doc["caption"] = caption[:1024]
        return await self._post_message(recipient_id, {"type": "document", "document": doc}, "document",
                                        text=caption, filename=filename)

    async def download_media(self, media: MediaRef) -> bytes:
        """Two steps: GET /{media_id} returns a short-lived URL, then GET that URL."""
        meta = await request_with_retry(lambda: self._client.get(f"{self._base}/{media.media_id}", headers=self._auth),
                                        what="whatsapp media lookup")
        if meta.status_code >= 400:
            raise ChannelError(f"media lookup failed: HTTP {meta.status_code}")
        url = meta.json().get("url")
        if not url:
            raise ChannelError("media lookup returned no url")
        data = await request_with_retry(lambda: self._client.get(url, headers=self._auth), what="whatsapp media download")
        if data.status_code >= 400:
            raise ChannelError(f"media download failed: HTTP {data.status_code}")
        return data.content
