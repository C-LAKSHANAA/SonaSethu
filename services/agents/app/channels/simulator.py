"""Local simulator channel: records every outbound message instead of sending it.

Used by scripts/simulate.py, the tests and the demo when no WhatsApp account
is configured. Nothing here pretends to be a real WhatsApp delivery: every
record is marked ``delivered=True`` only in the sense of "stored in the
simulator outbox", and the channel name is always ``simulator``.
"""
from __future__ import annotations

import uuid
from collections import defaultdict

from .base import Button, Channel, ChannelError, ChannelName, MediaRef, OutboundMessage

MAX_SIM_MEDIA_BYTES = 10 * 1024 * 1024


class SimulatorChannel(Channel):
    name = ChannelName.SIMULATOR

    def __init__(self) -> None:
        self.outbox: dict[str, list[OutboundMessage]] = defaultdict(list)
        self._media: dict[str, bytes] = {}
        self._hints: dict[str, str] = {}

    def register_media(self, content: bytes, transcript_hint: str | None = None) -> str:
        """Store uploaded simulator media in memory and return its media id.

        ``transcript_hint`` is what a simulated voice note says; only the mock
        speech provider uses it (real speech providers ignore it).
        """
        if len(content) > MAX_SIM_MEDIA_BYTES:
            raise ChannelError("simulator media too large")
        media_id = f"simmedia-{uuid.uuid4()}"
        self._media[media_id] = content
        if transcript_hint:
            self._hints[media_id] = transcript_hint[:2000]
        return media_id

    def transcript_hint(self, media_id: str) -> str | None:
        return self._hints.get(media_id)

    def _record(self, msg: OutboundMessage) -> OutboundMessage:
        msg.delivered = True
        msg.provider_message_id = f"sim-{uuid.uuid4()}"
        self.outbox[msg.recipient_id].append(msg)
        return msg

    def drain(self, recipient_id: str) -> list[OutboundMessage]:
        """Return and clear everything sent to ``recipient_id``."""
        return self.outbox.pop(recipient_id, [])

    async def send_text(self, recipient_id: str, text: str) -> OutboundMessage:
        return self._record(OutboundMessage(kind="text", recipient_id=recipient_id, text=text))

    async def send_buttons(self, recipient_id: str, text: str, buttons: list[Button]) -> OutboundMessage:
        self.check_buttons(buttons)
        return self._record(OutboundMessage(kind="buttons", recipient_id=recipient_id, text=text, buttons=buttons))

    async def send_voice(self, recipient_id: str, audio: bytes, mime_type: str = "audio/ogg") -> OutboundMessage:
        return self._record(OutboundMessage(kind="voice", recipient_id=recipient_id,
                                            text=f"[voice note, {len(audio)} bytes]"))

    async def send_document(self, recipient_id: str, content: bytes, filename: str,
                            mime_type: str = "application/pdf", caption: str | None = None) -> OutboundMessage:
        return self._record(OutboundMessage(kind="document", recipient_id=recipient_id, filename=filename,
                                            text=caption))

    async def download_media(self, media: MediaRef) -> bytes:
        content = self._media.get(media.media_id)
        if content is None:
            raise ChannelError("simulator media not found")
        return content
