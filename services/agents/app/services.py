"""Builds every component from Settings, choosing real or mock per integration."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

import httpx

from .agents.llm import LLMBackend, LocalBackend, LyzrBackend
from .audit.sink import LedgerAuditSink, MemoryAuditSink
from .channels.base import Channel
from .channels.idempotency import DedupStore
from .channels.simulator import SimulatorChannel
from .channels.telegram import TelegramChannel
from .channels.whatsapp import WhatsAppChannel
from .config import Settings
from .identity.directory import IdentityDirectory
from .intake.confirmation import ConfirmationStore
from .orchestration.conversation import Orchestrator
from .scheduler.muhurat_job import SentWarnings
from .speech.mock import MockSpeech
from .speech.pipeline import SpeechPipeline
from .speech.sarvam import SarvamSpeech
from .tools.client import LedgerClient
from .tools.mock_ledger import MOCK_AGENT_TOKEN, create_mock_ledger

log = logging.getLogger(__name__)


@dataclass
class Services:
    settings: Settings
    ledger: LedgerClient
    llm: LLMBackend
    speech: SpeechPipeline
    directory: IdentityDirectory
    audit: MemoryAuditSink
    orchestrator: Orchestrator
    simulator: SimulatorChannel
    whatsapp: WhatsAppChannel | None
    telegram: TelegramChannel | None
    sent_warnings: SentWarnings = field(default_factory=SentWarnings)
    mock_ledger_app: object | None = None

    def default_channel(self) -> Channel:
        return self.whatsapp or self.simulator


def build_services(settings: Settings) -> Services:
    directory = IdentityDirectory.from_file(settings.identity_file or None)

    mock_app = None
    if settings.use_mock_ledger:
        mock_app = create_mock_ledger(MOCK_AGENT_TOKEN, directory)
        ledger = LedgerClient("http://mock-ledger", MOCK_AGENT_TOKEN, timeout=settings.http_timeout_seconds,
                              transport=httpx.ASGITransport(app=mock_app))
        audit: MemoryAuditSink = LedgerAuditSink(ledger)
    else:
        ledger = LedgerClient(settings.ledger_base_url, settings.agent_token, timeout=settings.http_timeout_seconds)
        audit = LedgerAuditSink(ledger)

    llm: LLMBackend
    if settings.lyzr_live:
        llm = LyzrBackend(settings.lyzr_api_key, settings.lyzr_agent_ids, base_url=settings.lyzr_base_url,
                          user_id=settings.lyzr_user_id)
    else:
        llm = LocalBackend()

    provider = (SarvamSpeech(settings.sarvam_api_key, settings.sarvam_base_url, settings.sarvam_stt_model,
                             settings.sarvam_tts_model, settings.sarvam_tts_speaker)
                if settings.sarvam_live else MockSpeech())
    speech = SpeechPipeline(provider)

    whatsapp = (WhatsAppChannel(settings.whatsapp_token, settings.whatsapp_phone_id, settings.whatsapp_graph_version,
                                timeout=settings.http_timeout_seconds) if settings.whatsapp_live else None)
    telegram = TelegramChannel(settings.telegram_bot_token) if settings.telegram_live else None

    orchestrator = Orchestrator(ledger=ledger, llm=llm, speech=speech, directory=directory, audit=audit,
                                confirmations=ConfirmationStore(settings.confirmation_ttl_seconds),
                                dedup=DedupStore())
    return Services(settings=settings, ledger=ledger, llm=llm, speech=speech, directory=directory, audit=audit,
                    orchestrator=orchestrator, simulator=SimulatorChannel(), whatsapp=whatsapp, telegram=telegram,
                    mock_ledger_app=mock_app)
