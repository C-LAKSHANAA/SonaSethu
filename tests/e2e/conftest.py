"""pytest setup for tests/e2e. With no stack running (a plain `pytest` on a laptop) every scenario
skips with a hint; with E2E_REQUIRE_STACK=1 (CI) that is a failure instead."""
from __future__ import annotations

import os

import pytest

from .stack import Stack

RAVI_OWNER, RAVI_COUNTER, MANJU = "+919000000001", "+919000000002", "+919000000003"
LAKSHMI_OWNER, AGENT_ID = "+919000000011", "a9e47000-0000-4000-8000-00000000a9e4"


@pytest.fixture(scope="session")
def stack() -> Stack:
    s = Stack()
    if not s.reachable(s.ledger):
        msg = f"no ledger at {s.ledger_url} (start the stack: infra/up.ps1 or infra/up.sh)"
        if os.environ.get("E2E_REQUIRE_STACK") == "1":
            pytest.fail(msg)
        pytest.skip(msg)
    return s


@pytest.fixture(scope="session")
def people(stack: Stack) -> dict[str, dict]:
    p = {k: stack.party(v) for k, v in
         {"ravi": RAVI_OWNER, "ravi_counter": RAVI_COUNTER, "manju": MANJU, "lakshmi": LAKSHMI_OWNER}.items()}
    p["agent"] = {"id": AGENT_ID, "role": "agent", "name": "agent token"}
    return p


def headers(stack: Stack, person: dict) -> dict[str, str]:
    return stack.as_(person["id"], person["role"])
