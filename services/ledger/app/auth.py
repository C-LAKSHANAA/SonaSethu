"""
Phone + one-time-code login and JWTs.

- Codes are random, hashed at rest, expire in 10 minutes, and lock after 5 wrong tries.
- At most 5 codes per phone per hour.
- DEMO_LOGIN_CODE (if set) works ONLY for parties flagged is_demo (the seeded demo shop).
- The token carries party_id and role; who signs anything is always taken from it, never from a request body.
"""

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, Header
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .errors import ApiError
from .models import OtpCode, Party
from .sms import send_otp

JEWELLER_ROLES = {"jeweller_owner", "counter_staff"}
KARIGAR_ROLES = {"karigar", "karigar_helper"}


@dataclass(frozen=True)
class Caller:
    party: Party
    role: str

    @property
    def id(self) -> str:
        return self.party.id

    @property
    def side(self) -> str | None:
        if self.role in JEWELLER_ROLES:
            return "jeweller"
        if self.role in KARIGAR_ROLES:
            return "karigar"
        return None

    @property
    def karigar_id(self) -> str | None:
        """The karigar this login acts for (a helper acts for his karigar)."""
        if self.role == "karigar":
            return self.party.id
        if self.role == "karigar_helper":
            return self.party.employer_karigar_id
        return None


def normalise_phone(raw: str) -> str:
    digits = "".join(c for c in raw if c.isdigit())
    if raw.strip().startswith("+") and 8 <= len(digits) <= 15:
        return "+" + digits
    if len(digits) == 10 and digits[0] in "6789":
        return "+91" + digits
    if len(digits) == 12 and digits.startswith("91"):
        return "+" + digits
    raise ApiError(422, "VALIDATION_ERROR", "Enter a 10-digit Indian mobile number", {"field": "phone"})


def _hash(code: str, phone: str) -> str:
    return hmac.new(settings.jwt_secret.encode(), f"{phone}:{code}".encode(), hashlib.sha256).hexdigest()


def request_code(db: Session, raw_phone: str) -> None:
    phone = normalise_phone(raw_phone)
    party = db.scalar(select(Party).where(Party.phone == phone, Party.active.is_(True)))
    # Same answer whether or not the number is registered, so the API can't be used to probe numbers.
    if party is None:
        return
    since = datetime.now(timezone.utc) - timedelta(hours=1)
    recent = db.scalar(select(func.count()).select_from(OtpCode).where(OtpCode.phone == phone, OtpCode.created_at >= since)) or 0
    if recent >= settings.otp_requests_per_hour:
        raise ApiError(429, "RATE_LIMITED", "Too many codes requested. Try again in an hour.")
    if party.is_demo and settings.demo_login_code:
        return  # demo numbers use the fixed demo code; nothing is sent
    code = f"{secrets.randbelow(10**6):06d}"
    db.add(OtpCode(phone=phone, code_hash=_hash(code, phone), expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.otp_ttl_minutes)))
    db.flush()
    send_otp(phone, code, party.language)


def verify_code(db: Session, raw_phone: str, code: str) -> str:
    phone = normalise_phone(raw_phone)
    bad = ApiError(401, "INVALID_CODE", "Code is wrong or expired")
    if not (len(code) == 6 and code.isdigit()):
        raise bad
    party = db.scalar(select(Party).where(Party.phone == phone, Party.active.is_(True)))
    if party is None:
        raise bad
    if party.is_demo and settings.demo_login_code:
        if not hmac.compare_digest(code, settings.demo_login_code):
            raise bad
        return issue_token(party)
    otp = db.scalar(select(OtpCode).where(OtpCode.phone == phone, OtpCode.used.is_(False)).order_by(OtpCode.created_at.desc()))
    now = datetime.now(timezone.utc)
    if otp is None:
        raise bad
    expires = otp.expires_at if otp.expires_at.tzinfo else otp.expires_at.replace(tzinfo=timezone.utc)
    if expires < now or otp.attempts >= settings.otp_max_attempts:
        raise bad
    otp.attempts += 1
    if not hmac.compare_digest(otp.code_hash, _hash(code, phone)):
        if otp.attempts >= settings.otp_max_attempts:
            otp.used = True  # burn it: ask for a new code
        db.commit()  # count the attempt even though we raise
        raise bad
    otp.used = True
    return issue_token(party)


def issue_token(party: Party) -> str:
    exp = datetime.now(timezone.utc) + timedelta(hours=settings.token_hours)
    return jwt.encode({"party_id": party.id, "role": party.role, "exp": exp}, settings.jwt_secret, algorithm="HS256")


def current_caller(authorization: str | None = Header(default=None), db: Session = Depends(get_db)) -> Caller:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise ApiError(401, "UNAUTHORIZED", "Log in first")
    try:
        claims = jwt.decode(authorization.split(" ", 1)[1], settings.jwt_secret, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise ApiError(401, "UNAUTHORIZED", "Session expired. Log in again.")
    except jwt.InvalidTokenError:
        raise ApiError(401, "UNAUTHORIZED", "Log in first")
    party = db.get(Party, claims.get("party_id"))
    if party is None or not party.active or party.role != claims.get("role"):
        raise ApiError(401, "UNAUTHORIZED", "Log in first")
    return Caller(party=party, role=party.role)


def human_only(c: Caller) -> None:
    """Agents read and draft; they never sign, lock or move money."""
    if c.role == "agent":
        raise ApiError(403, "FORBIDDEN_ROLE", "Agents never sign, lock or move money")


def jeweller_side_only(c: Caller) -> None:
    if c.role not in JEWELLER_ROLES:
        raise ApiError(403, "FORBIDDEN_ROLE", "Jeweller side only")
