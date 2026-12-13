"""Channel abstraction: one normalized message format for every channel.

WhatsApp, Telegram and the local simulator all convert their payloads into an
``InboundMessage``. Business logic never sees a channel-specific payload.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ChannelName(str, Enum):
    WHATSAPP = "whatsapp"
    TELEGRAM = "telegram"
    SIMULATOR = "simulator"


class MessageType(str, Enum):
    TEXT = "text"
    AUDIO = "audio"
    IMAGE = "image"
    BUTTON_REPLY = "button_reply"
    UNSUPPORTED = "unsupported"


class MediaRef(BaseModel):
    """A pointer to media held by the channel (never the bytes themselves)."""
    model_config = ConfigDict(frozen=True)
    media_id: str
    mime_type: Optional[str] = None
    # Simulator only: a known transcript used by the mock speech provider.
    transcript_hint: Optional[str] = Field(default=None, max_length=2000)


class InboundMessage(BaseModel):
    """Normalized inbound message, identical in shape for every channel."""
    model_config = ConfigDict(frozen=True)

    message_id: str = Field(min_length=1, max_length=256)
    channel: ChannelName
    sender_id: str = Field(min_length=1, max_length=64)   # channel-verified sender (phone / chat id)
    message_type: MessageType
    text: Optional[str] = Field(default=None, max_length=4096)
    media: Optional[MediaRef] = None
    button_id: Optional[str] = Field(default=None, max_length=256)
    button_title: Optional[str] = Field(default=None, max_length=64)
    language: Optional[str] = None      # BCP-47 hint, if the channel knows it
    timestamp: datetime

    @field_validator("timestamp")
    @classmethod
    def _utc(cls, value: datetime) -> datetime:
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)

    @property
    def dedup_key(self) -> str:
        return f"{self.channel.value}:{self.message_id}"


class Button(BaseModel):
    id: str = Field(min_length=1, max_length=256)
    title: str = Field(min_length=1, max_length=20)   # WhatsApp limit for reply-button titles


class OutboundMessage(BaseModel):
    """What the bot sent, recorded for tests, the simulator and audit."""
    kind: str                       # text | buttons | voice | document
    recipient_id: str
    text: Optional[str] = None
    buttons: list[Button] = Field(default_factory=list)
    filename: Optional[str] = None
    delivered: bool = False         # True only when the channel API confirmed success
    provider_message_id: Optional[str] = None
    error: Optional[str] = None


class ChannelError(Exception):
    """Raised when a channel API fails after retries."""


class Channel(ABC):
    """Interface every channel adapter implements."""

    name: ChannelName

    @abstractmethod
    async def send_text(self, recipient_id: str, text: str) -> OutboundMessage: ...

    @abstractmethod
    async def send_buttons(self, recipient_id: str, text: str, buttons: list[Button]) -> OutboundMessage:
        """Send up to three reply buttons."""

    @abstractmethod
    async def send_voice(self, recipient_id: str, audio: bytes, mime_type: str = "audio/ogg") -> OutboundMessage: ...

    @abstractmethod
    async def send_document(self, recipient_id: str, content: bytes, filename: str,
                            mime_type: str = "application/pdf", caption: str | None = None) -> OutboundMessage: ...

    async def download_media(self, media: MediaRef) -> bytes:
        """Fetch media bytes for an inbound message."""
        raise ChannelError(f"{self.name.value} cannot download media")

    @staticmethod
    def check_buttons(buttons: list[Button]) -> None:
        if not 1 <= len(buttons) <= 3:
            raise ValueError("a reply-button message needs 1 to 3 buttons")
