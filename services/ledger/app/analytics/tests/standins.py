"""Make `app.*` importable for D's router tests.

Uses A's real app.routers.auth and app.security when they import (after merging main, with PyJWT
installed). Otherwise installs minimal stand-ins with the same names and A's published rules
(security.py on main), so the tests also run on a branch without A's code. Tests always override
get_current_user, so no JWT is ever checked here.
"""
from __future__ import annotations

import sys
import types
from pathlib import Path
from uuid import UUID

LEDGER = Path(__file__).resolve().parents[3]  # services/ledger


def ensure_app_importable() -> str:
    """Returns 'real' or 'stand-in'."""
    if str(LEDGER) not in sys.path:
        sys.path.insert(0, str(LEDGER))
    try:
        import app.routers.auth  # noqa: F401
        import app.security  # noqa: F401
        return "real"
    except Exception:
        _install()
        return "stand-in"


def _install() -> None:
    from pydantic import BaseModel

    auth = types.ModuleType("app.routers.auth")

    class TokenPayload(BaseModel):
        party_id: UUID
        role: str
        exp: int = 0

    async def get_current_user() -> TokenPayload:  # always overridden in tests
        raise RuntimeError("override get_current_user")

    auth.TokenPayload, auth.get_current_user = TokenPayload, get_current_user
    sec = types.ModuleType("app.security")
    sec.can_read_analytics = lambda role: role in ("jeweller_owner", "counter_staff", "karigar")

    def can_read_job(party_id, role, jeweller_id, karigar_id):
        if role == "agent":
            return True
        if role in ("jeweller_owner", "counter_staff"):
            return party_id == jeweller_id
        if role in ("karigar", "karigar_helper"):
            return party_id == karigar_id
        return False

    sec.can_read_job = can_read_job
    sys.modules["app.routers.auth"], sys.modules["app.security"] = auth, sec
