"""Manager: routes a parsed message to the agent that works for this person.

Routing is deterministic code (role + intent + a few keywords), so the
Manager can never hand a karigar's request to the jeweller's agent or give an
agent a tool outside its allowlist (the gateway enforces that again).
"""
from __future__ import annotations

import re

from ..intake.parser import normalize_text
from ..intake.schemas import IntakeResult
from ..tools.gateway import JEWELLER_ROLES, KARIGAR_ROLES
from .base import AgentContext, AgentReply
from .hisaab import Hisaab
from .muhurat import Muhurat
from .munim import Munim
from .panch import Panch
from .saathi import Saathi

_SETTLEMENT_RE = re.compile(r"\b(settle\w*|settlement|hisaab|hisab|statement|majoori|wastage margin|लेखा|ಲೆಕ್ಕ)\b")
_BENCHMARK_RE = re.compile(r"\b(loss|ghat|ghatti|benchmark|wastage|fairloss|normal\?|ನಷ್ಟ|घट)\b")
_JOBS_RE = re.compile(r"\b(jobs?|orders?|deadline|due|risk|kaam|kelasa|delivery date|muhurat|काम|ಕೆಲಸ)\b")
_CAPACITY_RE = re.compile(r"\b(busy|capacity|load|workload|free|khali|ಬ್ಯುಸಿ)\b")
_HELP_RE = re.compile(r"^(hi|hello|namaste|namaskara?|namaskaara|help|menu|start|/start|नमस्ते|ನಮಸ್ಕಾರ)\b")


class Manager:
    name = "manager"

    def __init__(self) -> None:
        self.saathi, self.munim, self.muhurat = Saathi(), Munim(), Muhurat()
        self.hisaab, self.panch = Hisaab(), Panch()

    def help(self, ctx: AgentContext) -> AgentReply:
        key = "help" if ctx.party.role in KARIGAR_ROLES else "help_jeweller"
        return AgentReply(agent=self.name, text=self.saathi.t(ctx, key, name=ctx.party.name))

    async def route(self, ctx: AgentContext, result: IntakeResult, text: str) -> AgentReply:
        role = ctx.party.role
        norm = normalize_text(text)
        intent = result.intent.value
        job_ref = result.job_ref

        if role not in KARIGAR_ROLES | JEWELLER_ROLES:
            return AgentReply(agent=self.name, text=self.saathi.t(ctx, "agent_not_for_role"), status="REFUSED")

        if intent == "RAISE_DISPUTE":
            if not job_ref:
                return AgentReply(agent=self.name, text=self.saathi.t(ctx, "clarify_job_ref"), status="CLARIFY")
            return await self.panch.dispute(ctx, job_ref)

        if job_ref and _SETTLEMENT_RE.search(norm):
            return await self.hisaab.explain(ctx, job_ref)
        if job_ref and _BENCHMARK_RE.search(norm):
            return await self.panch.benchmark(ctx, job_ref)

        if intent in ("ASK_BALANCE", "ASK_DUES"):
            if role in KARIGAR_ROLES:
                return await (self.saathi.dues(ctx) if intent == "ASK_DUES" else self.saathi.balance(ctx))
            return await self.munim.jobs_overview(ctx)

        if _CAPACITY_RE.search(norm):
            if role in KARIGAR_ROLES:
                return await self.saathi.capacity(ctx)
            return await self.munim.jobs_overview(ctx)
        if _JOBS_RE.search(norm):
            return await self.muhurat.jobs_report(ctx)
        if _HELP_RE.search(norm):
            return self.help(ctx)
        return AgentReply(agent=self.name, text=self.saathi.t(ctx, "not_understood"), status="CLARIFY")
