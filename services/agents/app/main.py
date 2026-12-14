"""SonaSetu agents service (FastAPI).

Routes
  GET  /health                     liveness
  GET  /status                     which integrations are REAL / MOCK / DISABLED (no secrets)
  GET  /webhooks/whatsapp          Meta webhook verification handshake
  POST /webhooks/whatsapp          inbound WhatsApp (signature-checked, then processed in background)
  POST /webhooks/telegram          inbound Telegram (secret-token checked)
  POST /simulator/messages         local simulator (dev only; SIMULATOR_ENABLED)
  POST /internal/muhurat/run       run the daily Muhurat check now
  GET  /internal/audit             recent agent-run records (hashes only, no message text)

Run:  uvicorn app.main:app --reload --port 8100   (from services/agents)
"""
from __future__ import annotations

import base64
import binascii
import hmac
import json
import logging
import uuid
from contextlib import asynccontextmanager
from datetime import date, datetime, timezone
from typing import Optional

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field

from .channels.base import ChannelError, ChannelName, InboundMessage, MediaRef, MessageType
from .channels.telegram import parse_update, verify_secret
from .channels.whatsapp import parse_webhook, verify_signature, verify_subscription
from .config import load_settings
from .scheduler.muhurat_job import run_once
from .services import Services, build_services

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("sonasetu.agents")

MAX_WEBHOOK_BYTES = 1_000_000


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = load_settings()
    services = build_services(settings)
    app.state.services = services
    for name, mode in settings.modes().items():
        log.info("integration %-26s %s", name, mode)
    scheduler = None
    if settings.scheduler_enabled:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        scheduler = AsyncIOScheduler(timezone="Asia/Kolkata")
        scheduler.add_job(_scheduled_muhurat, "cron", hour=settings.muhurat_cron_hour,
                          minute=settings.muhurat_cron_minute, args=[services], id="muhurat-daily",
                          max_instances=1, coalesce=True, replace_existing=True)
        scheduler.start()
        log.info("Muhurat daily run scheduled at %02d:%02d IST", settings.muhurat_cron_hour,
                 settings.muhurat_cron_minute)
    yield
    if scheduler:
        scheduler.shutdown(wait=False)
    await services.ledger.aclose()


app = FastAPI(title="SonaSetu agents service", version="0.1.0", lifespan=lifespan)


def _svc(request: Request) -> Services:
    return request.app.state.services


async def _scheduled_muhurat(services: Services) -> None:
    summary = await run_once(ledger=services.ledger, llm=services.llm, directory=services.directory,
                             channel=services.default_channel(), audit=services.audit, sent=services.sent_warnings)
    log.info("Muhurat run: %s", summary)


# ------------------------------------------------------------------- basics
@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/status")
async def status(request: Request) -> dict:
    s = _svc(request).settings
    from sonasetu_prompts import PROMPTS_VERSION
    return {"service": "sonasetu-agents", "prompts_version": PROMPTS_VERSION, "integrations": s.modes()}


# ----------------------------------------------------------------- WhatsApp
@app.get("/webhooks/whatsapp", response_class=PlainTextResponse)
async def whatsapp_verify(request: Request, hub_mode: Optional[str] = Query(None, alias="hub.mode"),
                          hub_token: Optional[str] = Query(None, alias="hub.verify_token"),
                          hub_challenge: Optional[str] = Query(None, alias="hub.challenge")) -> str:
    challenge = verify_subscription(hub_mode, hub_token, hub_challenge, _svc(request).settings.whatsapp_verify_token)
    if challenge is None:
        raise HTTPException(status_code=403, detail="verification failed")
    return challenge


@app.post("/webhooks/whatsapp")
async def whatsapp_inbound(request: Request, background: BackgroundTasks,
                           x_hub_signature_256: Optional[str] = Header(None)) -> dict:
    services = _svc(request)
    raw = await request.body()
    if len(raw) > MAX_WEBHOOK_BYTES:
        raise HTTPException(status_code=413, detail="payload too large")
    if not verify_signature(raw, x_hub_signature_256, services.settings.whatsapp_app_secret):
        log.warning("WhatsApp webhook rejected: bad or missing signature")
        raise HTTPException(status_code=403, detail="invalid signature")
    try:
        payload = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        raise HTTPException(status_code=400, detail="invalid JSON")
    messages = parse_webhook(payload)
    channel = services.whatsapp or services.simulator
    if services.whatsapp is None and messages:
        log.warning("WhatsApp sending is DISABLED (no token); replies go to the simulator outbox only")
        if services.settings.simulator_enabled:
            # Media uploaded through /simulator/media lives in the simulator; attach
            # its transcript hint so the mock speech provider can "hear" it.
            for i, msg in enumerate(messages):
                hint = services.simulator.transcript_hint(msg.media.media_id) if msg.media else None
                if hint and msg.media.transcript_hint is None:
                    media = msg.media.model_copy(update={"transcript_hint": hint})
                    messages[i] = msg.model_copy(update={"media": media})
    for msg in messages:
        background.add_task(services.orchestrator.handle, msg, channel)
    # Acknowledge fast: Meta retries slow webhooks, and dedup makes retries harmless.
    return {"status": "received", "messages": len(messages)}


# ----------------------------------------------------------------- Telegram
@app.post("/webhooks/telegram")
async def telegram_inbound(request: Request, background: BackgroundTasks,
                           x_telegram_bot_api_secret_token: Optional[str] = Header(None)) -> dict:
    services = _svc(request)
    if services.telegram is None:
        raise HTTPException(status_code=503, detail="telegram channel disabled")
    if not verify_secret(x_telegram_bot_api_secret_token, services.settings.telegram_webhook_secret):
        raise HTTPException(status_code=403, detail="invalid secret token")
    try:
        update = await request.json()
    except ValueError:
        raise HTTPException(status_code=400, detail="invalid JSON")
    msg = parse_update(update)
    if msg is not None:
        background.add_task(services.orchestrator.handle, msg, services.telegram)
    return {"ok": True}


# ---------------------------------------------------------------- simulator
class SimulatorIn(BaseModel):
    sender: str = Field(min_length=5, max_length=20, pattern=r"^\+?\d+$")
    text: Optional[str] = Field(default=None, max_length=4096)
    audio_base64: Optional[str] = None
    audio_mime: str = "audio/ogg"
    transcript: Optional[str] = Field(default=None, max_length=2000,
                                      description="what the voice note says (used only by mock speech)")
    image_base64: Optional[str] = None
    button_id: Optional[str] = Field(default=None, max_length=256)
    message_id: Optional[str] = Field(default=None, max_length=128)
    language: Optional[str] = Field(default=None, pattern=r"^(en|hi|kn)-IN$")


def _b64(value: str) -> bytes:
    try:
        return base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(status_code=400, detail="invalid base64")


@app.post("/simulator/messages")
async def simulator_message(body: SimulatorIn, request: Request) -> dict:
    services = _svc(request)
    if not services.settings.simulator_enabled:
        raise HTTPException(status_code=404, detail="simulator disabled")
    sim = services.simulator
    sender = body.sender.lstrip("+")
    common = dict(message_id=body.message_id or f"sim-{uuid.uuid4()}", channel=ChannelName.SIMULATOR,
                  sender_id=sender, timestamp=datetime.now(timezone.utc), language=body.language)
    if body.button_id:
        msg = InboundMessage(**common, message_type=MessageType.BUTTON_REPLY, button_id=body.button_id)
    elif body.audio_base64 is not None:
        media_id = sim.register_media(_b64(body.audio_base64))
        msg = InboundMessage(**common, message_type=MessageType.AUDIO,
                             media=MediaRef(media_id=media_id, mime_type=body.audio_mime,
                                            transcript_hint=body.transcript))
    elif body.image_base64 is not None:
        media_id = sim.register_media(_b64(body.image_base64))
        msg = InboundMessage(**common, message_type=MessageType.IMAGE, text=body.text,
                             media=MediaRef(media_id=media_id, mime_type="image/jpeg"))
    elif body.text is not None:
        msg = InboundMessage(**common, message_type=MessageType.TEXT, text=body.text)
    else:
        raise HTTPException(status_code=400, detail="send text, audio, image or button_id")

    turn = await services.orchestrator.handle(msg, sim)
    sim.drain(sender)
    return {
        "mode": services.settings.modes(),
        "normalized_event": json.loads(msg.model_dump_json()),
        "duplicate": turn.duplicate,
        "status": turn.status,
        "agent": turn.agent,
        "transcript": turn.transcript,
        "intake": turn.intake,
        "replies": [r.model_dump() for r in turn.replies],
        "audit": turn.audit.model_dump() if turn.audit else None,
    }


class SimulatorMediaIn(BaseModel):
    content_base64: str
    transcript: Optional[str] = Field(default=None, max_length=2000,
                                      description="what the voice note says (used only by mock speech)")


def _require_simulator(services: Services) -> None:
    if not services.settings.simulator_enabled:
        raise HTTPException(status_code=404, detail="simulator disabled")


@app.post("/simulator/media")
async def simulator_media(body: SimulatorMediaIn, request: Request) -> dict:
    """Upload media for a webhook-mode simulated message; returns a WhatsApp-style media id."""
    services = _svc(request)
    _require_simulator(services)
    try:
        media_id = services.simulator.register_media(_b64(body.content_base64), body.transcript)
    except ChannelError:
        raise HTTPException(status_code=413, detail="simulator media too large")
    return {"id": media_id}


@app.get("/simulator/outbox/{recipient}")
async def simulator_outbox(recipient: str, request: Request) -> dict:
    """Return and clear the replies the bot sent to ``recipient`` (webhook-mode simulator)."""
    services = _svc(request)
    _require_simulator(services)
    if not recipient.lstrip("+").isdigit() or len(recipient) > 20:
        raise HTTPException(status_code=400, detail="recipient must be a phone number")
    replies = services.simulator.drain(recipient.lstrip("+"))
    return {"replies": [r.model_dump() for r in replies]}


# ----------------------------------------------------------------- internal
def _check_internal(request: Request, token: Optional[str]) -> None:
    settings = _svc(request).settings
    if settings.internal_api_token:
        if not token or not hmac.compare_digest(token.encode(), settings.internal_api_token.encode()):
            raise HTTPException(status_code=401, detail="internal token required")
    elif not settings.simulator_enabled:
        raise HTTPException(status_code=403, detail="set AGENTS_INTERNAL_TOKEN to use internal endpoints")


@app.post("/internal/muhurat/run")
async def muhurat_run(request: Request, x_internal_token: Optional[str] = Header(None),
                      day: Optional[date] = None) -> dict:
    _check_internal(request, x_internal_token)
    services = _svc(request)
    channel = services.default_channel()
    summary = await run_once(ledger=services.ledger, llm=services.llm, directory=services.directory,
                             channel=channel, audit=services.audit, sent=services.sent_warnings, today=day)
    sent = {k: [m.text for m in v] for k, v in services.simulator.outbox.items()} if channel is services.simulator else {}
    if channel is services.simulator:
        services.simulator.outbox.clear()
    return {"channel": channel.name.value, "summary": summary.__dict__, "simulator_outbox": sent}


@app.get("/internal/audit")
async def audit_log(request: Request, x_internal_token: Optional[str] = Header(None), limit: int = 20) -> dict:
    _check_internal(request, x_internal_token)
    records = list(_svc(request).audit.records)[-max(1, min(limit, 200)):]
    return {"records": [r.model_dump() for r in records]}


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception) -> JSONResponse:
    log.exception("unhandled error")
    return JSONResponse(status_code=500, content={"error": {"code": "INTERNAL_ERROR",
                                                            "message": "internal error", "details": {}}})
