"""Configuration for the SonaSetu agents service.

All credentials come from environment variables (see .env.example).
Every external integration has a *mode*: if its credentials are missing the
service still starts and uses a clearly labelled local mock instead.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

SERVICE_ROOT = Path(__file__).resolve().parent.parent          # services/agents
REPO_ROOT = SERVICE_ROOT.parent.parent                         # repository root
PROMPTS_PACKAGE_DIR = REPO_ROOT / "packages" / "prompts"

# Make the prompts package (packages/prompts/sonasetu_prompts) importable.
if str(PROMPTS_PACKAGE_DIR) not in sys.path:
    sys.path.insert(0, str(PROMPTS_PACKAGE_DIR))


def _load_dotenv(path: Path) -> None:
    """Minimal .env loader (KEY=VALUE lines). Existing env vars win."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def _flag(name: str, default: bool = False) -> bool:
    value = _env(name)
    if not value:
        return default
    return value.lower() in {"1", "true", "yes", "on"}


# Placeholder values copied from .env.example must never count as real keys.
_PLACEHOLDER_PREFIXES = ("your-", "changeme", "xxx", "<")


def _real(value: str) -> str:
    if not value or value.lower().startswith(_PLACEHOLDER_PREFIXES) or value.endswith("-agent-id"):
        return ""
    return value


@dataclass
class Settings:
    # Ledger service (Person A)
    ledger_base_url: str = ""
    agent_token: str = ""
    use_mock_ledger: bool = True

    # Lyzr
    lyzr_api_key: str = ""
    lyzr_base_url: str = "https://agent-prod.studio.lyzr.ai"
    lyzr_agent_ids: dict[str, str] = field(default_factory=dict)
    lyzr_user_id: str = "sonasetu-agents"

    # Sarvam
    sarvam_api_key: str = ""
    sarvam_base_url: str = "https://api.sarvam.ai"
    sarvam_stt_model: str = "saaras:v4"
    sarvam_tts_model: str = "bulbul:v3"
    sarvam_tts_speaker: str = "shubh"

    # WhatsApp Cloud API
    whatsapp_token: str = ""
    whatsapp_phone_id: str = ""
    whatsapp_verify_token: str = ""
    whatsapp_app_secret: str = ""
    whatsapp_graph_version: str = "v21.0"

    # Telegram
    telegram_bot_token: str = ""
    telegram_webhook_secret: str = ""

    # Service
    internal_api_token: str = ""
    simulator_enabled: bool = True
    confirmation_ttl_seconds: int = 600
    muhurat_cron_hour: int = 8
    muhurat_cron_minute: int = 0
    scheduler_enabled: bool = False
    identity_file: str = ""
    http_timeout_seconds: float = 10.0

    # ---- derived modes -------------------------------------------------
    @property
    def lyzr_live(self) -> bool:
        return bool(self.lyzr_api_key)

    @property
    def sarvam_live(self) -> bool:
        return bool(self.sarvam_api_key)

    @property
    def whatsapp_live(self) -> bool:
        return bool(self.whatsapp_token and self.whatsapp_phone_id)

    @property
    def telegram_live(self) -> bool:
        return bool(self.telegram_bot_token)

    def modes(self) -> dict[str, str]:
        """Human-readable integration modes, safe to print (no secrets)."""
        return {
            "ledger": "MOCK (in-process mock ledger)" if self.use_mock_ledger else f"REAL ({self.ledger_base_url})",
            "lyzr": "REAL (Lyzr Agent API)" if self.lyzr_live else "LOCAL (deterministic templates, no LLM)",
            "sarvam": "REAL (Sarvam API)" if self.sarvam_live else "MOCK (no speech; transcript sidecar / text only)",
            "whatsapp": "REAL (Cloud API)" if self.whatsapp_live else "DISABLED (no WHATSAPP_TOKEN/PHONE_ID)",
            "whatsapp_signature_check": "ON" if self.whatsapp_app_secret else "OFF -> POST webhook rejected",
            "telegram": "REAL (Bot API)" if self.telegram_live else "DISABLED (no TELEGRAM_BOT_TOKEN)",
            "simulator": "ENABLED" if self.simulator_enabled else "DISABLED",
            "scheduler": "APScheduler daily" if self.scheduler_enabled else "manual trigger only",
        }


def load_settings(env_file: Path | None = None) -> Settings:
    # Tests and the regression runner set SONASETU_SKIP_DOTENV=1 so a developer's
    # real .env can never make them call paid or live services.
    if os.environ.get("SONASETU_SKIP_DOTENV") != "1":
        _load_dotenv(env_file or SERVICE_ROOT / ".env")
    ledger_url = _env("LEDGER_BASE_URL")
    agent_token = _real(_env("AGENT_TOKEN"))
    agent_ids = {
        name.lower(): _real(_env(f"LYZR_AGENT_ID_{name}"))
        for name in ("INTAKE", "MUNIM", "SAATHI", "MUHURAT", "HISAAB", "PANCH", "MANAGER")
    }
    use_mock = _flag("USE_MOCK_LEDGER", default=not (ledger_url and agent_token))
    return Settings(
        ledger_base_url=ledger_url,
        agent_token=agent_token,
        use_mock_ledger=use_mock,
        lyzr_api_key=_real(_env("LYZR_API_KEY")),
        lyzr_base_url=_env("LYZR_BASE_URL", "https://agent-prod.studio.lyzr.ai"),
        lyzr_agent_ids={k: v for k, v in agent_ids.items() if v},
        sarvam_api_key=_real(_env("SARVAM_API_KEY")),
        sarvam_stt_model=_env("SARVAM_STT_MODEL", "saaras:v4"),
        sarvam_tts_model=_env("SARVAM_TTS_MODEL", "bulbul:v3"),
        sarvam_tts_speaker=_env("SARVAM_TTS_SPEAKER", "shubh"),
        whatsapp_token=_real(_env("WHATSAPP_TOKEN")),
        whatsapp_phone_id=_real(_env("WHATSAPP_PHONE_ID")),
        whatsapp_verify_token=_real(_env("WHATSAPP_VERIFY_TOKEN")),
        whatsapp_app_secret=_real(_env("WHATSAPP_APP_SECRET")),
        whatsapp_graph_version=_env("WHATSAPP_GRAPH_VERSION", "v21.0"),
        telegram_bot_token=_real(_env("TELEGRAM_BOT_TOKEN")),
        telegram_webhook_secret=_real(_env("TELEGRAM_WEBHOOK_SECRET")),
        internal_api_token=_real(_env("AGENTS_INTERNAL_TOKEN")),
        simulator_enabled=_flag("SIMULATOR_ENABLED", default=True),
        confirmation_ttl_seconds=int(_env("CONFIRMATION_TTL_SECONDS", "600")),
        muhurat_cron_hour=int(_env("MUHURAT_CRON_HOUR", "8")),
        muhurat_cron_minute=int(_env("MUHURAT_CRON_MINUTE", "0")),
        scheduler_enabled=_flag("SCHEDULER_ENABLED", default=False),
        identity_file=_env("IDENTITY_FILE"),
    )
