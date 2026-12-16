"""Runtime settings, all from environment variables. Production refuses to start with unsafe defaults."""

import os
from dataclasses import dataclass, field


def _bool(name: str, default: bool) -> bool:
    v = os.environ.get(name)
    return default if v is None else v.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    env: str = field(default_factory=lambda: os.environ.get("APP_ENV", "development"))
    database_url: str = field(default_factory=lambda: os.environ.get("DATABASE_URL", "sqlite:///./sonasetu.db"))
    jwt_secret: str = field(default_factory=lambda: os.environ.get("JWT_SECRET", ""))
    token_hours: int = field(default_factory=lambda: int(os.environ.get("TOKEN_HOURS", "12")))
    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: tuple(
            o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()
        )
    )
    # Seeds a demo shop (Ravi Jewellers, karigar Manjunath K., ...) on an empty database.
    seed_demo: bool = field(default_factory=lambda: _bool("SEED_DEMO", True))
    # When set, the seeded demo phone numbers (and only those) accept this fixed code. Never for real users.
    demo_login_code: str = field(default_factory=lambda: os.environ.get("DEMO_LOGIN_CODE", ""))
    # Demo deployment only: shops registered on it (and people they add) log in with the demo code, since no SMS is sent.
    demo_open_signup: bool = field(default_factory=lambda: _bool("DEMO_OPEN_SIGNUP", False))
    # SMS provider for real OTPs: "console" (dev only), "msg91" or "twilio".
    sms_provider: str = field(default_factory=lambda: os.environ.get("SMS_PROVIDER") or "console")
    public_web_url: str = field(default_factory=lambda: os.environ.get("PUBLIC_WEB_URL", "http://localhost:3000"))
    otp_max_attempts: int = 5
    otp_ttl_minutes: int = 10
    otp_requests_per_hour: int = 5

    @property
    def demo_without_sms(self) -> bool:
        """A demo deployment: a fixed demo code is set and no SMS provider. Shops registered here get demo logins."""
        return self.demo_open_signup and bool(self.demo_login_code) and self.sms_provider == "console"

    @property
    def is_production(self) -> bool:
        return self.env == "production"

    def check(self) -> None:
        if self.is_production:
            if len(self.jwt_secret) < 32:
                raise RuntimeError("JWT_SECRET must be set to at least 32 random characters in production")
            if self.sms_provider == "console" and not self.demo_login_code:
                # A demo deployment (seeded shop + fixed demo code) may run without SMS; real shops need it.
                raise RuntimeError("Set SMS_PROVIDER to msg91 or twilio in production")
            if "*" in self.cors_origins:
                raise RuntimeError("CORS_ORIGINS must list your web origins, not '*'")


def get_settings() -> Settings:
    s = Settings()
    if not s.jwt_secret and not s.is_production:
        # Development only: a per-process random secret, so a forgotten env var never ships a known key.
        import secrets

        object.__setattr__(s, "jwt_secret", os.environ.setdefault("JWT_SECRET", secrets.token_urlsafe(48)))
    s.check()
    return s


settings = get_settings()
