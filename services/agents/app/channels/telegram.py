"""Telegram Bot API adapter (fallback channel).

Inbound: ``Update`` objects from a webhook, optionally protected by the
``X-Telegram-Bot-Api-Secret-Token`` header set via ``setWebhook(secret_token=...)``.
Outbound: sendMessage (with inline keyboard for buttons), sendVoice, sendDocument.
"""
from __future__ import annotations

import hmac
import logging
from datetime import datetime, timezone
from typing import Any

import httpx

from .base import (Button, Channel, ChannelError, ChannelName, InboundMessage, MediaRef,
                   MessageType, OutboundMessage)
from .http_retry import request_with_retry

log = logging.getLogger(__name__)

API_BASE = "https://api.telegram.org"


def verify_secret(header_value: str | None, expected: str) -> bool:
    """If a webhook secret is configured, the header must match it exactly."""
    if not expected:
        return True
    return header_value is not None and hmac.compare_digest(header_value.encode(), expected.encode())


def _ts(value: Any) -> datetime:
    try:
        return datetime.fromtimestamp(int(value), tz=timezone.utc)
    except (TypeError, ValueError):
        return datetime.now(timezone.utc)


def parse_update(update: dict[str, Any]) -> InboundMessage | None:
    """Normalize a Telegram Update. Returns None for updates we do not handle."""
    if not isinstance(update, dict) or "update_id" not in update:
        return None
    update_id = str(update["update_id"])
    callback = update.get("callback_query")
    if callback:
        message = callback.get("message") or {}
        chat_id = (message.get("chat") or {}).get("id") or (callback.get("from") or {}).get("id")
        if chat_id is None:
            return None
        return InboundMessage(
            message_id=f"cb-{callback.get('id', update_id)}", channel=ChannelName.TELEGRAM,
            sender_id=str(chat_id), message_type=MessageType.BUTTON_REPLY,
            button_id=str(callback.get("data", ""))[:256] or None,
            timestamp=datetime.now(timezone.utc))
    message = update.get("message")
    if not message:
        return None
    chat = message.get("chat") or {}
    if chat.get("id") is None:
        return None
    common = dict(message_id=f"{chat['id']}-{message.get('message_id', update_id)}",
                  channel=ChannelName.TELEGRAM, sender_id=str(chat["id"]), timestamp=_ts(message.get("date")))
    lang = (message.get("from") or {}).get("language_code")
    if "text" in message:
        return InboundMessage(**common, message_type=MessageType.TEXT, text=str(message["text"])[:4096],
                              language=_bcp47(lang))
    voice = message.get("voice") or message.get("audio")
    if voice:
        return InboundMessage(**common, message_type=MessageType.AUDIO, language=_bcp47(lang),
                              media=MediaRef(media_id=str(voice["file_id"]), mime_type=voice.get("mime_type")))
    photos = message.get("photo")
    if photos:
        largest = photos[-1]
        return InboundMessage(**common, message_type=MessageType.IMAGE, text=message.get("caption"),
                              media=MediaRef(media_id=str(largest["file_id"]), mime_type="image/jpeg"))
    return InboundMessage(**common, message_type=MessageType.UNSUPPORTED)


def _bcp47(code: str | None) -> str | None:
    return {"hi": "hi-IN", "kn": "kn-IN", "en": "en-IN"}.get((code or "").split("-")[0])


class TelegramChannel(Channel):
    name = ChannelName.TELEGRAM

    def __init__(self, token: str, client: httpx.AsyncClient | None = None, timeout: float = 10.0) -> None:
        self._token = token
        self._client = client or httpx.AsyncClient(timeout=timeout)

    def _url(self, method: str) -> str:
        return f"{API_BASE}/bot{self._token}/{method}"

    async def _call(self, method: str, record: OutboundMessage, *, json: dict | None = None,
                    data: dict | None = None, files: dict | None = None) -> OutboundMessage:
        try:
            resp = await request_with_retry(
                lambda: self._client.post(self._url(method), json=json, data=data, files=files),
                what=f"telegram {method}")
            body = resp.json()
        except (httpx.HTTPError, ValueError) as exc:
            record.error = f"telegram error: {type(exc).__name__}"
            return record
        if resp.status_code >= 400 or not body.get("ok"):
            record.error = f"HTTP {resp.status_code}: {str(body.get('description', ''))[:100]}"
            return record
        record.provider_message_id = str((body.get("result") or {}).get("message_id", ""))
        record.delivered = True
        return record

    async def send_text(self, recipient_id: str, text: str) -> OutboundMessage:
        text = text[:4096]
        return await self._call("sendMessage", OutboundMessage(kind="text", recipient_id=recipient_id, text=text),
                                json={"chat_id": recipient_id, "text": text})

    async def send_buttons(self, recipient_id: str, text: str, buttons: list[Button]) -> OutboundMessage:
        self.check_buttons(buttons)
        # Telegram callback_data is limited to 64 bytes.
        keyboard = [[{"text": b.title, "callback_data": b.id[:64]}] for b in buttons]
        record = OutboundMessage(kind="buttons", recipient_id=recipient_id, text=text, buttons=buttons)
        return await self._call("sendMessage", record,
                                json={"chat_id": recipient_id, "text": text,
                                      "reply_markup": {"inline_keyboard": keyboard}})

    async def send_voice(self, recipient_id: str, audio: bytes, mime_type: str = "audio/ogg") -> OutboundMessage:
        return await self._call("sendVoice", OutboundMessage(kind="voice", recipient_id=recipient_id),
                                data={"chat_id": recipient_id}, files={"voice": ("reply.ogg", audio, mime_type)})

    async def send_document(self, recipient_id: str, content: bytes, filename: str,
                            mime_type: str = "application/pdf", caption: str | None = None) -> OutboundMessage:
        data = {"chat_id": recipient_id}
        if caption:
            data["caption"] = caption[:1024]
        record = OutboundMessage(kind="document", recipient_id=recipient_id, filename=filename, text=caption)
        return await self._call("sendDocument", record, data=data, files={"document": (filename, content, mime_type)})

    async def download_media(self, media: MediaRef) -> bytes:
        resp = await request_with_retry(
            lambda: self._client.get(self._url("getFile"), params={"file_id": media.media_id}), what="telegram getFile")
        body = resp.json() if resp.status_code < 500 else {}
        path = (body.get("result") or {}).get("file_path")
        if not body.get("ok") or not path:
            raise ChannelError("telegram getFile failed")
        data = await request_with_retry(
            lambda: self._client.get(f"{API_BASE}/file/bot{self._token}/{path}"), what="telegram file download")
        if data.status_code >= 400:
            raise ChannelError(f"telegram file download failed: HTTP {data.status_code}")
        return data.content
