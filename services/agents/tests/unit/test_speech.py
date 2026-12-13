"""Sarvam adapter (mocked HTTP) and fallback to text."""
import base64
from datetime import datetime, timezone

import httpx
import pytest

from app.channels.base import ChannelName, InboundMessage, MediaRef, MessageType
from app.channels.simulator import SimulatorChannel
from app.speech.base import SpeechError
from app.speech.mock import MockSpeech
from app.speech.pipeline import SpeechPipeline
from app.speech.sarvam import SarvamSpeech


def sarvam(handler):
    return SarvamSpeech("KEY", client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))


@pytest.mark.anyio
async def test_stt_success_sends_documented_fields():
    seen = {}

    def handler(request: httpx.Request):
        seen["url"] = str(request.url)
        seen["key"] = request.headers.get("api-subscription-key")
        seen["body"] = request.content
        return httpx.Response(200, json={"request_id": "r1", "transcript": "J-1043 casting ho gaya",
                                         "language_code": "hi-IN", "language_probability": 0.9})

    t = await sarvam(handler).transcribe(b"OggS...", "audio/ogg; codecs=opus")
    assert t.text == "J-1043 casting ho gaya" and t.language == "hi-IN" and t.provider == "sarvam"
    assert seen["url"] == "https://api.sarvam.ai/speech-to-text" and seen["key"] == "KEY"
    for field in (b'name="model"', b"saaras:v4", b'name="mode"', b"codemix", b'name="language_code"', b"unknown"):
        assert field in seen["body"]


@pytest.mark.anyio
async def test_stt_errors_raise_speech_error():
    with pytest.raises(SpeechError):
        await sarvam(lambda r: httpx.Response(403, json={"error": {"message": "bad key"}})).transcribe(b"x")
    with pytest.raises(SpeechError):
        await sarvam(lambda r: httpx.Response(200, json={"transcript": ""})).transcribe(b"x")
    with pytest.raises(SpeechError):
        await sarvam(lambda r: httpx.Response(200)).transcribe(b"")      # empty audio


@pytest.mark.anyio
async def test_tts_decodes_audio():
    def handler(request):
        import json
        body = json.loads(request.content)
        assert body["language_code"] == "kn-IN" and body["speaker"] and body["model"] == "bulbul:v3"
        return httpx.Response(200, json={"request_id": "r", "audios": [base64.b64encode(b"AUDIO").decode()]})

    out = await sarvam(handler).synthesize("ಹೌದು", "kn-IN")
    assert out.audio == b"AUDIO"


def audio_msg(hint=None):
    return InboundMessage(message_id="a1", channel=ChannelName.SIMULATOR, sender_id="1",
                          message_type=MessageType.AUDIO, timestamp=datetime.now(timezone.utc),
                          media=MediaRef(media_id="m", transcript_hint=hint))


@pytest.mark.anyio
async def test_pipeline_falls_back_to_text_on_failure():
    failing = SpeechPipeline(sarvam(lambda r: httpx.Response(500)))
    sim = SimulatorChannel()
    sim._media["m"] = b"x"
    outcome = await failing.transcribe_message(audio_msg(), sim)
    assert outcome.failed and outcome.transcript is None

    mock = SpeechPipeline(MockSpeech())
    assert (await mock.transcribe_message(audio_msg(), sim)).failed
    ok = await mock.transcribe_message(audio_msg("casting ho gaya"), sim)
    assert not ok.failed and ok.transcript.text == "casting ho gaya"
    assert await mock.readback_audio("x", "en-IN") is None


@pytest.mark.anyio
async def test_voice_failure_asks_user_to_type(services):
    from tests.conftest import KARIGAR
    msg = InboundMessage(message_id="v-fail", channel=ChannelName.SIMULATOR, sender_id=KARIGAR,
                         message_type=MessageType.AUDIO, timestamp=datetime.now(timezone.utc),
                         media=MediaRef(media_id="none"))
    turn = await services.orchestrator.handle(msg, services.simulator)
    assert turn.status == "CLARIFY" and "J-1042" in turn.replies[0].text    # example of what to type
    assert services.mock_ledger_app.state.drafts == []
