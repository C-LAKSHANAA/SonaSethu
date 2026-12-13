"""Speech pipeline: download -> transcribe, with graceful fallback to text."""
from __future__ import annotations

import logging
from dataclasses import dataclass

from ..channels.base import Channel, ChannelError, InboundMessage
from .base import SpeechError, SpeechProvider, Transcript
from .mock import MockSpeech

log = logging.getLogger(__name__)


@dataclass
class SpeechOutcome:
    transcript: Transcript | None
    failed: bool
    reason: str = ""


class SpeechPipeline:
    def __init__(self, provider: SpeechProvider) -> None:
        self.provider = provider

    async def transcribe_message(self, msg: InboundMessage, channel: Channel) -> SpeechOutcome:
        """Never raises: on any failure the caller asks the user to type instead."""
        if msg.media is None:
            return SpeechOutcome(None, True, "no media")
        hint = msg.media.transcript_hint
        try:
            if isinstance(self.provider, MockSpeech):
                transcript = await self.provider.transcribe(b"", msg.media.mime_type, msg.language, hint=hint)
            else:
                audio = await channel.download_media(msg.media)
                transcript = await self.provider.transcribe(audio, msg.media.mime_type, msg.language)
        except (SpeechError, ChannelError) as exc:
            log.info("speech fallback to text: %s", exc)
            return SpeechOutcome(None, True, str(exc))
        except Exception as exc:  # malformed audio, unexpected provider response
            log.warning("speech unexpected failure: %s", type(exc).__name__)
            return SpeechOutcome(None, True, "unexpected speech failure")
        return SpeechOutcome(transcript, False)

    async def readback_audio(self, text: str, language: str) -> bytes | None:
        """Optional TTS read-back; None when unavailable (text is always sent too)."""
        try:
            return (await self.provider.synthesize(text, language)).audio
        except SpeechError:
            return None
        except Exception:
            log.warning("tts unexpected failure")
            return None
