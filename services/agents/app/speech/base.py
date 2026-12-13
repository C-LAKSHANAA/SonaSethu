"""Provider-independent speech interface (Sarvam today, Bhashini later)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from pydantic import BaseModel

SUPPORTED_LANGUAGES = ("en-IN", "hi-IN", "kn-IN")


class Transcript(BaseModel):
    text: str
    language: Optional[str] = None          # BCP-47, None if not detected
    provider: str
    # A transcript is never trusted for numbers: it always goes through
    # Intake parsing and an explicit read-back confirmation.


class SynthesizedAudio(BaseModel):
    audio: bytes
    mime_type: str
    provider: str


class SpeechError(Exception):
    """Speech failed; callers must fall back to text."""


class SpeechProvider(ABC):
    name: str

    @abstractmethod
    async def transcribe(self, audio: bytes, mime_type: str | None = None,
                         language: str | None = None) -> Transcript:
        """Speech-to-text. ``language=None`` means auto-detect."""

    @abstractmethod
    async def synthesize(self, text: str, language: str) -> SynthesizedAudio:
        """Text-to-speech for read-backs."""
