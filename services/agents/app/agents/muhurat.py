"""Muhurat: deadlines and capacity. Warns early; never changes a date itself."""
from __future__ import annotations

from datetime import date

from .base import AMBER_P_LATE, AgentContext, AgentReply, BaseAgent, risk_label_key


def milestone_label(name: str) -> str:
    return name.replace("_", " ")


class Muhurat(BaseAgent):
    name = "muhurat"

    async def open_jobs_with_risk(self, ctx: AgentContext) -> list[tuple[object, object | None]]:
        """[(job, RiskForecast | None)] for the principal's open jobs."""
        res = await self.tool(ctx, "list_jobs")
        if not res.ok:
            raise RuntimeError(res.error_code or "LEDGER_ERROR")
        out = []
        for job in res.data:
            if job.status in ("CLOSED", "RETURNED", "SETTLING"):
                continue
            risk = await self.tool(ctx, "get_risk", {"job_id": str(job.id)})
            out.append((job, risk.data if risk.ok else None))
        return out

    def warning_text(self, ctx: AgentContext, job, risk) -> str:
        key = "risk_warning_karigar" if ctx.party.role in ("karigar", "karigar_helper") else "risk_warning_jeweller"
        return self.t(ctx, key, job_ref=job.job_ref or str(job.id)[:8], due=job.occasion_date or "-",
                      risk_label=self.t(ctx, risk_label_key(risk.p_late)),
                      drivers="; ".join(risk.drivers) if risk.drivers else "-")

    async def jobs_report(self, ctx: AgentContext) -> AgentReply:
        try:
            jobs = await self.open_jobs_with_risk(ctx)
        except RuntimeError:
            return AgentReply(agent=self.name, text=self.t(ctx, "ledger_unavailable"), status="ERROR")
        if not jobs:
            return await self.finalize(ctx, self.t(ctx, "jobs_none"))
        lines = [self.t(ctx, "jobs_header")]
        for job, risk in jobs:
            risk_part = self.t(ctx, "jobs_risk_part", risk_label=self.t(ctx, risk_label_key(risk.p_late))) if risk else ""
            lines.append(self.t(ctx, "jobs_line", job_ref=job.job_ref or str(job.id)[:8],
                                design=job.design_category or "-", due=job.occasion_date or "-",
                                status=job.status or "-", risk_part=risk_part))
        for job, risk in jobs:
            if risk and risk.p_late > AMBER_P_LATE:
                lines.append(self.warning_text(ctx, job, risk))
        return await self.finalize(ctx, "\n".join(lines))

    async def draft_milestone(self, ctx: AgentContext, payload: dict, today: date | None = None) -> AgentReply:
        res = await self.tool(ctx, "draft_milestone", {
            "job_id": payload["job_id"], "milestone_name": payload["milestone_name"],
            "actual_date": (today or date.today()).isoformat()})
        if not res.ok:
            return AgentReply(agent=self.name, status="ERROR", text=self.t(ctx, "draft_failed", code=res.error_code))
        return AgentReply(agent=self.name, status="DRAFTED",
                          text=self.t(ctx, "draft_milestone_saved", job_ref=payload["job_ref"],
                                      milestone=milestone_label(payload["milestone_name"])))
