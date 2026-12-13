"""Hisaab: explains the settlement the ledger computed. Never computes, never signs.

Every number in the reply is formatted from a ``SettlementProposal`` field
returned by POST /settlements/draft (computed by packages/finegold in the
ledger). The golden test J-1042 must read: issued 91.600 g, piece 87.203 g,
scrap 1.374 g, loss 3.023 g (3.30%), allowed 2.748 g (3.00%), excess 0.275 g.
"""
from __future__ import annotations

from ..intake.readback import grams, percent_from_bp, rupees
from .base import AgentContext, AgentReply, BaseAgent


class Hisaab(BaseAgent):
    name = "hisaab"

    async def explain(self, ctx: AgentContext, job_ref: str) -> AgentReply:
        found = await self.find_job(ctx, job_ref)
        if not found.ok:
            return self.tool_failure(ctx, found)
        if found.data is None:
            return AgentReply(agent=self.name, text=self.t(ctx, "unknown_job", job_ref=job_ref), status="CLARIFY")
        job = found.data
        res = await self.tool(ctx, "compute_settlement_draft", {"job_id": str(job.id)})
        if not res.ok:
            if res.error_code in ("LEDGER_UNAVAILABLE", "LEDGER_TIMEOUT", "UNAUTHORIZED", "BAD_RESPONSE",
                                  "FORBIDDEN_ROLE"):
                return self.tool_failure(ctx, res)
            return AgentReply(agent=self.name, status="CLARIFY",
                              text=self.t(ctx, "settlement_not_ready", job_ref=job_ref, code=res.error_code))
        return await self.finalize(ctx, self.render(ctx, job_ref, res.data), res.data.model_dump(mode="json"))

    def render(self, ctx: AgentContext, job_ref: str, sp) -> str:
        if sp.excess_mg > 0:
            excess_line = self.t(ctx, "settlement_excess", excess_g=grams(sp.excess_mg))
        else:
            margin = sp.wastage_margin_mg if sp.wastage_margin_mg is not None else 0
            excess_line = self.t(ctx, "settlement_within", margin_g=grams(margin))
        return self.t(
            ctx, "settlement_explain", job_ref=job_ref,
            issued_g=grams(sp.issued_fine_mg), piece_g=grams(sp.piece_fine_mg), scrap_g=grams(sp.scrap_fine_mg),
            loss_g=grams(sp.actual_loss_mg), loss_pct=percent_from_bp(sp.actual_loss_bp),
            allowed_g=grams(sp.allowed_wastage_mg), allowed_pct=percent_from_bp(sp.allowed_wastage_bp),
            excess_line=excess_line,
            rate_rs=rupees(sp.gold_rate_paise_per_g) if sp.gold_rate_paise_per_g is not None else "-",
            rate_source=sp.gold_rate_source or "-")
