"""Panch: neutral benchmarking and dispute help. Points at numbers, never people."""
from __future__ import annotations

from ..guardrails.checks import contains_blame
from ..intake.readback import percent_from_bp
from .base import AgentContext, AgentReply, BaseAgent


class Panch(BaseAgent):
    name = "panch"

    async def benchmark(self, ctx: AgentContext, job_ref: str) -> AgentReply:
        found = await self.find_job(ctx, job_ref)
        if not found.ok:
            return self.tool_failure(ctx, found)
        if found.data is None:
            return AgentReply(agent=self.name, text=self.t(ctx, "unknown_job", job_ref=job_ref), status="CLARIFY")
        res = await self.tool(ctx, "get_benchmark", {"job_id": str(found.data.id)})
        if not res.ok:
            return self.tool_failure(ctx, res)
        b = res.data
        lines = [self.t(ctx, "benchmark_explain", job_ref=job_ref, band_label=self.t(ctx, f"band_{b.band}"),
                        low_pct=percent_from_bp(b.expected_low_bp), high_pct=percent_from_bp(b.expected_high_bp),
                        actual_pct=percent_from_bp(b.actual_loss_bp) if b.actual_loss_bp is not None else "-",
                        n_comparables=len(b.comparables))]
        # Reasons come from D's benchmark; drop any that would blame a person.
        lines += [self.t(ctx, "benchmark_reason", reason=r) for r in b.reasons if not contains_blame(r)]
        if b.pattern_flag:
            lines.append(self.t(ctx, "benchmark_pattern"))
        if b.band != "NORMAL":
            lines.append(self.t(ctx, "benchmark_next_steps"))
        return await self.finalize(ctx, "\n".join(lines), b.model_dump(mode="json"))

    async def dispute(self, ctx: AgentContext, job_ref: str) -> AgentReply:
        """Raising a dispute is a human action in the app (POST /disputes is not
        open to the agent role). Panch explains the next step and the benchmark."""
        intro = self.t(ctx, "dispute_received", job_ref=job_ref)
        bench = await self.benchmark(ctx, job_ref)
        if bench.status in ("OK",):
            return await self.finalize(ctx, f"{intro}\n\n{bench.text}")
        return AgentReply(agent=self.name, text=intro)

    def refuse_blame(self, ctx: AgentContext) -> AgentReply:
        return AgentReply(agent=self.name, text=self.t(ctx, "refuse_blame"), status="REFUSED")
