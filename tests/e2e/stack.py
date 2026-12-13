"""The running SonaSetu stack, as the end-to-end scenarios see it (owner: D).

Everything goes over HTTP to the services started by infra/up.ps1 / infra/up.sh (or CI's compose job).
Settings come from the environment:

    E2E_LEDGER_URL   default http://localhost:8000
    E2E_AGENTS_URL   default http://localhost:8100
    JWT_SECRET       the stack's own secret (infra/.env); used to sign test logins, as A's tests do
    E2E_AGENTS_LEDGER  "live" (default) or "mock" when the agents run with USE_MOCK_LEDGER=1
    E2E_REQUIRE_STACK  "1" in CI: an unreachable stack is a failure, not a skip

Outcomes: PASS; FAIL (the endpoint exists and is wrong); PENDING (an endpoint the scenario needs is not in
the ledger's live /openapi.json yet). PENDING is a skip whose reason starts with "PENDING", and
report.py lists them with their owner, so the nightly report says what is missing as well as what broke.
"""
from __future__ import annotations

import json
import os
import re
import time
import uuid
from functools import cached_property
from pathlib import Path
from typing import Any

import httpx
import pytest

REPO = Path(__file__).resolve().parents[2]
SEED = REPO / "seed" / "out" / "seed.json"


def _norm(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "{}", path.rstrip("/") or "/")


class Stack:
    def __init__(self) -> None:
        self.ledger_url = os.environ.get("E2E_LEDGER_URL", "http://localhost:8000").rstrip("/")
        self.agents_url = os.environ.get("E2E_AGENTS_URL", "http://localhost:8100").rstrip("/")
        self.jwt_secret = os.environ.get("JWT_SECRET", "")
        self.agents_ledger = os.environ.get("E2E_AGENTS_LEDGER", "live")
        self.ledger = httpx.Client(base_url=self.ledger_url, timeout=30)
        self.agents = httpx.Client(base_url=self.agents_url, timeout=60)

    # ---------------------------------------------------------------- reachability and routes

    def reachable(self, client: httpx.Client) -> bool:
        try:
            return client.get("/health").status_code == 200
        except httpx.HTTPError:
            return False

    @cached_property
    def routes(self) -> set[str]:
        """'POST /settlements/{}' style keys for every route the live ledger serves."""
        spec = self.ledger.get("/openapi.json").json()
        return {f"{m.upper()} {_norm(p)}" for p, ops in spec.get("paths", {}).items() for m in ops
                if m in ("get", "post", "put", "patch", "delete")}

    def missing(self, *needed: str) -> list[str]:
        return [n for n in needed if f"{n.split(' ', 1)[0]} {_norm(n.split(' ', 1)[1])}" not in self.routes]

    def require(self, owner: str, *needed: str) -> None:
        """Skip as PENDING when the ledger does not serve these routes yet."""
        gone = self.missing(*needed)
        if gone:
            pytest.skip(f"PENDING ({owner}): not served yet: {', '.join(gone)}")

    # ---------------------------------------------------------------- people

    @cached_property
    def seed(self) -> dict[str, Any]:
        return json.loads(SEED.read_text(encoding="utf-8"))

    def party(self, phone: str) -> dict[str, Any]:
        return next(p for p in self.seed["parties"] if p["phone_number"] == phone)

    def job(self, ref: str) -> dict[str, Any]:
        return next(j for j in self.seed["jobs"] if j["job_ref"] == ref)

    def token(self, party_id: str, role: str, minutes: int = 30) -> str:
        """A login for a seeded person, signed with the stack's JWT_SECRET (same claims as /auth/verify)."""
        import jwt

        if not self.jwt_secret:
            pytest.skip("PENDING (setup): JWT_SECRET is not set; export it from infra/.env")
        return jwt.encode({"party_id": str(party_id), "role": role, "exp": int(time.time()) + 60 * minutes},
                          self.jwt_secret, algorithm="HS256")

    def as_(self, party_id: str, role: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token(party_id, role)}"}

    @staticmethod
    def new_id() -> str:
        return str(uuid.uuid4())


def error_code(r: httpx.Response) -> str | None:
    try:
        body = r.json()
    except ValueError:
        return None
    if isinstance(body, dict) and isinstance(body.get("error"), dict):
        return body["error"].get("code")
    return None
