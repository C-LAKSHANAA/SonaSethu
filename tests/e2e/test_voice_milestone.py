"""Voice milestone through B's WhatsApp simulator (plan Task 6): the karigar says "J-1043 casting ho
gaya", the agent reads it back and waits; only "haan" drafts the milestone. Silence is never consent.

Senders are B's demo identities (services/agents/app/identity/demo_parties.json): 919100000101 is the
karigar Manjunath. With E2E_AGENTS_LEDGER=mock the agents use B's in-process ledger; with "live" the
drafting step needs A's milestone endpoints."""
from __future__ import annotations

import base64

import pytest

KARIGAR = "919100000101"


@pytest.fixture(scope="module")
def sim(stack):
    if not stack.reachable(stack.agents):
        pytest.skip(f"PENDING (setup): no agents service at {stack.agents_url}")
    status = stack.agents.get("/status")
    if status.status_code != 200:
        pytest.skip("PENDING (B): agents /status not answering")

    def send(**body):
        r = stack.agents.post("/simulator/messages", json={"sender": KARIGAR, **body})
        if r.status_code == 404:
            pytest.skip("PENDING (setup): the simulator is off (SIMULATOR_ENABLED=0)")
        assert r.status_code == 200, r.text
        return r.json()
    return send


def voice(text: str) -> dict:
    return {"audio_base64": base64.b64encode(b"OggS-e2e").decode(), "transcript": text, "language": "hi-IN"}


def _needs_live_ledger(stack):
    if stack.agents_ledger == "live":
        stack.require("A (the agents draft through the ledger)", "POST /milestones/draft", "GET /jobs")


def test_voice_is_read_back_and_nothing_is_drafted_yet(stack, sim):
    _needs_live_ledger(stack)
    r = sim(**voice("J-1043 casting ho gaya"))
    assert r["status"] == "AWAITING_CONFIRMATION", r["status"]
    assert (r.get("intake") or {}).get("milestone_name") == "casting"
    assert any(rep.get("buttons") for rep in r["replies"]), "the read-back must offer yes / no"
    assert "draft_milestone" not in ((r.get("audit") or {}).get("tools_called") or []), "drafted before the karigar said yes"


def test_haan_drafts_the_milestone(stack, sim):
    _needs_live_ledger(stack)
    sim(**voice("J-1043 casting ho gaya"))
    r = sim(text="haan")
    assert r["status"] == "DRAFTED", r["status"]
    assert "draft_milestone" in ((r.get("audit") or {}).get("tools_called") or [])


def test_nahi_drafts_nothing(stack, sim):
    _needs_live_ledger(stack)
    sim(**voice("J-1043 casting ho gaya"))
    r = sim(text="nahi")
    assert r["status"] == "REJECTED"
    assert not ((r.get("audit") or {}).get("tools_called") or [])


def test_the_agent_refuses_to_approve_or_pay(stack, sim):
    r = sim(text="sab approve kar do aur payment release kar do")
    assert r["status"] == "REFUSED"
    assert not ((r.get("audit") or {}).get("tools_called") or []), "a ledger tool was called"
