"""Offline speech provider for local development and tests.

It does not recognise speech. In the simulator a voice note can carry a
``transcript_hint`` (what the speaker said); otherwise transcription fails and
the user is asked to type, exactly as with a real speech outage.
"""
from __future__ import annotations

from .base import SpeechError, SpeechProvider, SynthesizedAudio, Transcript


class MockSpeech(SpeechProvider):
    name = "mock"

    async def transcribe(self, audio: bytes, mime_type: str | None = None,
                         language: str | None = None, hint: str | None = None) -> Transcript:
        if hint:
            return Transcript(text=hint, language=language, provider=self.name)
        raise SpeechError("mock speech has no transcript for this audio")

    async def synthesize(self, text: str, language: str) -> SynthesizedAudio:
        raise SpeechError("mock speech cannot synthesize audio")
