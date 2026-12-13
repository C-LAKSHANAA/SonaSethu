"""Sarvam AI speech provider.

Verified against docs.sarvam.ai (Dec 2026):
* STT  ``POST https://api.sarvam.ai/speech-to-text`` (multipart: file, model,
  mode, language_code). Header ``api-subscription-key``. Model ``saaras:v4``.
  ``language_code="unknown"`` auto-detects; ``mode="codemix"`` keeps Hinglish /
  Kanglish as spoken. Synchronous REST accepts up to 30 s of audio; OGG/Opus
  (WhatsApp voice notes) is a listed input format.
  Response: ``{request_id, transcript, language_code, language_probability}``.
* TTS  ``POST https://api.sarvam.ai/text-to-speech`` (JSON: text, language_code,
  model, speaker, output_audio_codec, speech_sample_rate). Max 2,500 chars.
  Response: ``{request_id, audios: [<base64>]}``.
"""
from __future__ import annotations

import base64
import logging

import httpx

from ..channels.http_retry import request_with_retry
from .base import SUPPORTED_LANGUAGES, SpeechError, SpeechProvider, SynthesizedAudio, Transcript

log = logging.getLogger(__name__)

MAX_AUDIO_BYTES = 5 * 1024 * 1024    # ~30 s of compressed voice is far below this
TTS_MAX_CHARS = 2500


class SarvamSpeech(SpeechProvider):
    name = "sarvam"

    def __init__(self, api_key: str, base_url: str = "https://api.sarvam.ai",
                 stt_model: str = "saaras:v4", tts_model: str = "bulbul:v3", speaker: str = "shubh",
                 client: httpx.AsyncClient | None = None, timeout: float = 20.0) -> None:
        self._key = api_key
        self._base = base_url.rstrip("/")
        self._stt_model = stt_model
        self._tts_model = tts_model
        self._speaker = speaker
        self._client = client or httpx.AsyncClient(timeout=timeout)

    @property
    def _headers(self) -> dict[str, str]:
        return {"api-subscription-key": self._key}

    async def transcribe(self, audio: bytes, mime_type: str | None = None,
                         language: str | None = None) -> Transcript:
        if not audio:
            raise SpeechError("empty audio")
        if len(audio) > MAX_AUDIO_BYTES:
            raise SpeechError("audio too large for synchronous transcription")
        mime = (mime_type or "audio/ogg").split(";")[0].strip()
        ext = {"audio/ogg": "ogg", "audio/mpeg": "mp3", "audio/wav": "wav", "audio/x-wav": "wav",
               "audio/mp4": "m4a", "audio/aac": "aac", "audio/webm": "webm", "audio/amr": "amr"}.get(mime, "ogg")
        form = {
            "model": self._stt_model,
            "mode": "codemix",
            "language_code": language if language in SUPPORTED_LANGUAGES else "unknown",
        }
        try:
            resp = await request_with_retry(
                lambda: self._client.post(f"{self._base}/speech-to-text", headers=self._headers, data=form,
                                          files={"file": (f"voice.{ext}", audio, mime)}),
                attempts=2, what="sarvam stt")
        except httpx.HTTPError as exc:
            raise SpeechError(f"sarvam stt transport error: {type(exc).__name__}") from exc
        if resp.status_code >= 400:
            raise SpeechError(f"sarvam stt HTTP {resp.status_code}")
        try:
            body = resp.json()
        except ValueError as exc:
            raise SpeechError("sarvam stt returned invalid JSON") from exc
        text = str(body.get("transcript") or "").strip()
        if not text:
            raise SpeechError("empty transcript")
        return Transcript(text=text, language=body.get("language_code") or None, provider=self.name)

    async def synthesize(self, text: str, language: str) -> SynthesizedAudio:
        payload = {
            "text": text[:TTS_MAX_CHARS],
            "language_code": language if language in SUPPORTED_LANGUAGES else "en-IN",
            "model": self._tts_model,
            "speaker": self._speaker,          # always explicit: SDK default is not valid for current models
            "output_audio_codec": "opus",      # WhatsApp voice notes are OGG/Opus
            "speech_sample_rate": 16000,       # opus needs a rate other than 22050
        }
        try:
            resp = await request_with_retry(
                lambda: self._client.post(f"{self._base}/text-to-speech", headers=self._headers, json=payload),
                attempts=2, what="sarvam tts")
        except httpx.HTTPError as exc:
            raise SpeechError(f"sarvam tts transport error: {type(exc).__name__}") from exc
        if resp.status_code >= 400:
            raise SpeechError(f"sarvam tts HTTP {resp.status_code}")
        try:
            audios = resp.json().get("audios") or []
            audio = base64.b64decode(audios[0])
        except (ValueError, IndexError, TypeError) as exc:
            raise SpeechError("sarvam tts returned no audio") from exc
        return SynthesizedAudio(audio=audio, mime_type="audio/ogg", provider=self.name)
