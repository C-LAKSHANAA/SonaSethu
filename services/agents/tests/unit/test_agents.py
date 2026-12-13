"""Agents: golden settlement, LLM output guard, privacy, neutrality, routing, Lyzr adapter."""
import json

import httpx
import pytest

from app.agents.base import AgentContext
from app.agents.hisaab import Hisaab
from app.agents.llm import LLMBackend, LLMError, LyzrBackend
from app.agents.manager import Manager
from app.agents.munim import Munim
from app.agents.panch import Panch
from app.agents.saathi import Saathi
from app.audit.sink import AgentRun, LedgerAuditSink, input_hash
from app.guardrails.checks import contains_blame
from app.identity.directory import IdentityDirectory
from app.intake.agent import run_intake
from app.intake.parser import parse
from app.agents.llm import LocalBackend
from app.tools.client import LedgerClient
from app.tools.gateway import ToolGateway
from app.tools.mock_ledger import MOCK_AGENT_TOKEN, create_mock_ledger

DIRECTORY = IdentityDirectory.from_file(None)
K1, K2 = "00000000-0000-4000-8000-000000000101", "00000000-0000-4000-8000-000000000102"
J1, J2 = "00000000-0000-4000-8000-000000000001", "00000000-0000-4000-8000-000000000002"


class FakeLLM(LLMBackend):
    name, live = "fake", True

    def __init__(self, reply=None, error=False):
        self.reply, self.error, self.prompts = reply, error, []

    async def run(self, agent, message, session_id):
        self.prompts.append(message)
        if self.error:
            raise LLMError("down")
        return self.reply(message) if callable(self.reply) else self.reply


def ctx_for(party_id, llm=None, language="en-IN"):
    app = create_mock_ledger(MOCK_AGENT_TOKEN, DIRECTORY)
    client = LedgerClient("http://mock-ledger", MOCK_AGENT_TOKEN, transport=httpx.ASGITransport(app=app))
    return AgentContext(party=DIRECTORY.get(party_id), language=language, gateway=ToolGateway(client),
                        llm=llm or LocalBackend(), directory=DIRECTORY)


@pytest.mark.anyio
async def test_golden_j1042_explanation_uses_ledger_numbers_exactly():
    reply = await Hisaab().explain(ctx_for(K1), "J-1042")
    for figure in ("91.600", "87.203", "1.374", "3.023", "3.30", "2.748",
                   "3.00", "0.275"):
        assert figure in reply.text, figure
    assert "MOCK" in reply.text            # the fixture rate is labelled, never passed off as real
    assert not contains_blame(reply.text)


@pytest.mark.anyio
async def test_llm_rewording_kept_only_if_numbers_unchanged():
    base = (await Hisaab().explain(ctx_for(K1), "J-1042")).text
    same = await Hisaab().explain(ctx_for(K1, FakeLLM(lambda m: "Here it is: " + json.loads(m)["draft_reply"])),
                                  "J-1042")
    assert same.used_llm and same.text.startswith("Here it is:")
    changed = await Hisaab().explain(ctx_for(K1, FakeLLM(lambda m: json.loads(m)["draft_reply"]
                                                         .replace("0.275", "0.000"))), "J-1042")
    assert not changed.used_llm and changed.llm_rejected and changed.text == base
    down = await Hisaab().explain(ctx_for(K1, FakeLLM(error=True)), "J-1042")
    assert down.text == base and down.llm_rejected == "llm_error"


@pytest.mark.anyio
async def test_panch_is_neutral():
    reply = await Panch().benchmark(ctx_for(K1), "J-1042")
    assert "BORDERLINE" in reply.text.upper() or "borderline" in reply.text.lower()
    assert not contains_blame(reply.text)
    blame_llm = FakeLLM(lambda m: json.loads(m)["draft_reply"] + " The karigar stole it.")
    guarded = await Panch().benchmark(ctx_for(K1, blame_llm), "J-1042")
    assert not contains_blame(guarded.text)
    assert not contains_blame(Panch().refuse_blame(ctx_for(K1)).text)


@pytest.mark.anyio
async def test_saathi_privacy_between_karigars():
    reply = await Saathi().balance(ctx_for(K2))
    assert "Ravi Jewellers" in reply.text
    assert "Lakshmi" not in reply.text and "Shree" not in reply.text       # Manjunath's jewellers
    other = await Hisaab().explain(ctx_for(K2), "J-1042")                  # Manjunath's job
    assert "91.600" not in other.text


@pytest.mark.anyio
async def test_saathi_shows_all_three_jewellers_for_k1():
    reply = await Saathi().balance(ctx_for(K1))
    for name in ("Ravi Jewellers", "Lakshmi Gold House", "Shree Ornaments"):
        assert name in reply.text


@pytest.mark.anyio
async def test_munim_sees_only_own_jobs():
    reply = await Munim().jobs_overview(ctx_for(J2))
    assert "J-1043" in reply.text and "J-1042" not in reply.text and "J-1050" not in reply.text


@pytest.mark.anyio
@pytest.mark.parametrize("party,text,agent", [
    (K1, "mera hisaab batao", "saathi"), (K1, "J-1042 ka settlement samjhao", "hisaab"),
    (K1, "J-1042 dispute karna hai", "panch"), (K1, "how much loss on J-1042 compared to others", "panch"),
    (J1, "what is my balance", "munim"), (K1, "my jobs", "muhurat"), (K1, "asdf qwerty", "manager"),
])
async def test_manager_routing(party, text, agent):
    reply = await Manager().route(ctx_for(party), parse(text).result, text)
    assert reply.agent == agent, reply.text


@pytest.mark.anyio
async def test_lyzr_request_shape_and_errors():
    seen = {}

    def handler(request):
        seen.update(url=str(request.url), key=request.headers["x-api-key"], body=json.loads(request.content))
        return httpx.Response(200, json={"response": "hello"})
    lyzr = LyzrBackend("K", {"saathi": "agent-1"}, base_url="https://agent-prod.studio.lyzr.ai", user_id="u",
                       client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    assert await lyzr.run("saathi", "hi", "s1") == "hello"
    assert seen["url"] == "https://agent-prod.studio.lyzr.ai/v3/inference/chat/" and seen["key"] == "K"
    assert seen["body"] == {"user_id": "u", "agent_id": "agent-1", "session_id": "agent-1-s1", "message": "hi"}
    assert await lyzr.run("panch", "hi", "s1") is None                   # no agent id configured
    bad = LyzrBackend("K", {"saathi": "a"}, base_url="https://x", user_id="u",
                      client=httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(401))))
    with pytest.raises(LLMError):
        await bad.run("saathi", "hi", "s")


@pytest.mark.anyio
async def test_intake_llm_cannot_override_numbers():
    llm = FakeLLM(json.dumps({"intent": "WEIGHT_READING", "job_ref": "J-1042", "weight_mg": 95300,
                              "purity_ppt": 916, "language": "en-IN", "confidence": 0.99,
                              "needs_clarification": False}))
    out = await run_intake("J-1042 95.200 gram 22 karat", None, llm, "s")
    assert out.result.needs_clarification and out.result.weight_mg == 95200
    garbage = await run_intake("J-1042 95.200 gram", None, FakeLLM("not json"), "s")
    assert garbage.result.weight_mg == 95200 and garbage.source == "rules"
    pii = FakeLLM("{}")
    await run_intake("J-1042 95 gram, call me on 9876543210", None, pii, "s")
    assert "9876543210" not in pii.prompts[0]       # PII is redacted before it reaches the LLM


@pytest.mark.anyio
async def test_audit_record_hashes_input_and_persists():
    app = create_mock_ledger(MOCK_AGENT_TOKEN, DIRECTORY)
    client = LedgerClient("http://mock-ledger", MOCK_AGENT_TOKEN, transport=httpx.ASGITransport(app=app))
    sink = LedgerAuditSink(client)
    run = await sink.record(AgentRun(agent_name="saathi", input_hash=input_hash("m1", "call 9876543210"),
                                     tools_called=["read_my_account"], output={"status": "OK"}))
    assert run.persisted and len(app.state.agent_runs) == 1
    assert "9876543210" not in json.dumps(app.state.agent_runs)
    assert input_hash("m1", "call 9876543210") == input_hash("m1", "call 9123456789")   # PII redacted first
