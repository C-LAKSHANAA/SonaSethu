"""Hisaab: explains the settlement numbers the ledger computed. Never computes, never signs.

Every number in the reply is formatted from a ledger field:
* the mass balance from POST /analysis/summary (read-only, computed by
  packages/finegold in the ledger from LOCKED entries);
* the gold rate and wastage margin from GET /settlements/read.

It never calls POST /settlements/draft: drafting a settlement is a *settle*
operation and is forbidden to agent tokens. The golden test J-1042 must read:
issued 91.600 g, piece 87.203 g, scrap 1.374 g, loss 3.023 g (3.30%),
allowed 2.748 g (3.00%), excess 0.275 g.
"""
from __future__ import annotations

from ..intake.readback import grams, percent_from_bp, rupees
from .base import AgentContext, AgentReply, BaseAgent

_REQUIRED = ("issued_fine_mg", "piece_fine_mg", "scrap_fine_mg", "actual_loss_mg", "actual_loss_bp",
             "allowed_wastage_mg", "allowed_wastage_bp", "excess_mg")
_INFRA_ERRORS = ("LEDGER_UNAVAILABLE", "LEDGER_TIMEOUT", "UNAUTHORIZED", "BAD_RESPONSE", "FORBIDDEN_ROLE")


class Hisaab(BaseAgent):
    name = "hisaab"

    async def explain(self, ctx: AgentContext, job_ref: str) -> AgentReply:
        found = await self.find_job(ctx, job_ref)
        if not found.ok:
            return self.tool_failure(ctx, found)
        if found.data is None:
            return AgentReply(agent=self.name, text=self.t(ctx, "unknown_job", job_ref=job_ref), status="CLARIFY")
        job = found.data
        summary = await self.tool(ctx, "analysis_summary", {"job_id": str(job.id)})
        if not summary.ok:
            if summary.error_code in _INFRA_ERRORS:
                return self.tool_failure(ctx, summary)
            return self._not_ready(ctx, job_ref, summary.error_code)
        s = summary.data
        if any(getattr(s, f) is None for f in _REQUIRED):
            return self._not_ready(ctx, job_ref, "INCOMPLETE")
        rows = await self.tool(ctx, "read_settlements", {"job_id": str(job.id)})
        row = rows.data[0] if rows.ok and rows.data else None      # rate/margin are optional extras
        facts = {"summary": s.model_dump(mode="json"), "settlement": row.model_dump(mode="json") if row else None}
        return await self.finalize(ctx, self.render(ctx, job_ref, s, row), facts)

    def _not_ready(self, ctx: AgentContext, job_ref: str, code: str | None) -> AgentReply:
        return AgentReply(agent=self.name, status="CLARIFY",
                          text=self.t(ctx, "settlement_not_ready", job_ref=job_ref, code=code or "-"))

    def render(self, ctx: AgentContext, job_ref: str, s, row=None) -> str:
        if s.excess_mg > 0:
            excess_line = self.t(ctx, "settlement_excess", excess_g=grams(s.excess_mg))
        else:
            margin = row.wastage_margin_mg if row is not None and row.wastage_margin_mg is not None else None
            excess_line = self.t(ctx, "settlement_within", margin_g=grams(margin) if margin is not None else "-")
        rate = row.gold_rate_paise_per_g if row is not None else None
        return self.t(
            ctx, "settlement_explain", job_ref=job_ref,
            issued_g=grams(s.issued_fine_mg), piece_g=grams(s.piece_fine_mg), scrap_g=grams(s.scrap_fine_mg),
            loss_g=grams(s.actual_loss_mg), loss_pct=percent_from_bp(s.actual_loss_bp),
            allowed_g=grams(s.allowed_wastage_mg), allowed_pct=percent_from_bp(s.allowed_wastage_bp),
            excess_line=excess_line,
            rate_rs=rupees(rate) if rate is not None else "-",
            rate_source=(row.gold_rate_source if row is not None and row.gold_rate_source else "-"))
