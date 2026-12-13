"""Common agent machinery.

Every agent follows the same safe pattern:
1. code decides which tools to call (from the agent's allowlist, via the gateway);
2. code builds a complete, correct reply from the tool results (``draft``);
3. if an LLM is configured for this agent, it may *reword* the draft in the
   user's language; the rewording is kept only if ``check_output`` passes
   (no new numbers, no blame). Otherwise the draft is sent as is.
"""
from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass, field
from typing import Any

from sonasetu_prompts import message

from ..channels.base import Button
from ..guardrails.checks import check_output, redact_pii
from ..identity.directory import IdentityDirectory, Party
from ..tools.gateway import ToolGateway
from ..tools.schemas import ToolResult
from ..tools.wrappers import ToolContext
from .llm import LLMBackend, LLMError

log = logging.getLogger(__name__)

AMBER_P_LATE = 0.30     # thresholds from the implementation plan (D's forecast spec)
RED_P_LATE = 0.60


@dataclass
class AgentContext:
    party: Party
    language: str
    gateway: ToolGateway
    llm: LLMBackend
    directory: IdentityDirectory
    idempotency_key: str | None = None

    @property
    def session_id(self) -> str:
        return hashlib.sha256(self.party.party_id.encode()).hexdigest()[:16]


@dataclass
class AgentReply:
    agent: str
    text: str
    buttons: list[Button] = field(default_factory=list)
    document: tuple[bytes, str] | None = None
    used_llm: bool = False
    llm_rejected: str | None = None
    status: str = "OK"                  # OK | REFUSED | CLARIFY | ERROR | DRAFTED
    speak: bool = False                 # also send a TTS voice read-back (when speech is live)


class BaseAgent:
    name = "base"

    def t(self, ctx: AgentContext, key: str, **values: Any) -> str:
        return message(key, ctx.language, **values)

    async def tool(self, ctx: AgentContext, tool: str, args: dict[str, Any] | None = None) -> ToolResult:
        tctx = ToolContext(party_id=ctx.party.party_id, role=ctx.party.role, agent=self.name,
                           idempotency_key=ctx.idempotency_key)
        return await ctx.gateway.call(tctx, tool, args)

    async def find_job(self, ctx: AgentContext, job_ref: str):
        res = await self.tool(ctx, "find_job_by_ref", {"job_ref": job_ref})
        return res

    async def finalize(self, ctx: AgentContext, draft: str, facts: dict[str, Any] | None = None,
                       **reply_kwargs: Any) -> AgentReply:
        """Optionally let the LLM reword ``draft``; keep it only if it passes the guard."""
        reply = AgentReply(agent=self.name, text=draft, **reply_kwargs)
        if not ctx.llm.live:
            return reply
        request = json.dumps({
            "task": "Reword draft_reply for the user. Keep every number exactly. Add nothing.",
            "language": ctx.language,
            "draft_reply": draft,
            "facts": json.loads(redact_pii(json.dumps(facts or {}, default=str, ensure_ascii=False))),
        }, ensure_ascii=False)
        try:
            candidate = await ctx.llm.run(self.name, request, ctx.session_id)
        except LLMError as exc:
            log.info("%s: LLM unavailable, using draft (%s)", self.name, exc)
            reply.llm_rejected = "llm_error"
            return reply
        if candidate is None:
            return reply
        ok, reason = check_output(candidate, draft)
        if ok:
            reply.text, reply.used_llm = candidate.strip(), True
        else:
            log.warning("%s: LLM reply rejected by output guard: %s", self.name, reason)
            reply.llm_rejected = reason
        return reply

    def tool_failure(self, ctx: AgentContext, res: ToolResult) -> AgentReply:
        if res.error_code in ("LEDGER_UNAVAILABLE", "LEDGER_TIMEOUT", "UNAUTHORIZED", "BAD_RESPONSE"):
            return AgentReply(agent=self.name, text=self.t(ctx, "ledger_unavailable"), status="ERROR")
        if res.error_code == "FORBIDDEN_ROLE":
            return AgentReply(agent=self.name, text=self.t(ctx, "refuse_forbidden"), status="REFUSED")
        return AgentReply(agent=self.name, text=self.t(ctx, "ledger_unavailable"), status="ERROR")


def risk_label_key(p_late: float) -> str:
    if p_late > RED_P_LATE:
        return "risk_label_high"
    if p_late > AMBER_P_LATE:
        return "risk_label_medium"
    return "risk_label_low"
