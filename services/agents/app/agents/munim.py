"""Munim: the jeweller's agent. Sees only the jeweller's own jobs, and only a
coarse busy level for any karigar."""
from __future__ import annotations

from ..intake.readback import grams
from ..tools.gateway import JEWELLER_ROLES
from .base import AgentContext, AgentReply, BaseAgent, risk_label_key


class Munim(BaseAgent):
    name = "munim"

    def serves(self, role: str) -> bool:
        return role in JEWELLER_ROLES

    async def jobs_overview(self, ctx: AgentContext) -> AgentReply:
        res = await self.tool(ctx, "list_jobs")
        if not res.ok:
            return self.tool_failure(ctx, res)
        open_jobs = [j for j in res.data if j.status not in ("CLOSED",)]
        if not open_jobs:
            return await self.finalize(ctx, self.t(ctx, "jobs_none"))
        lines = [self.t(ctx, "jobs_header")]
        karigars: dict[str, str] = {}
        for job in open_jobs:
            risk = await self.tool(ctx, "get_risk", {"job_id": str(job.id)})
            risk_part = (self.t(ctx, "jobs_risk_part", risk_label=self.t(ctx, risk_label_key(risk.data.p_late)))
                         if risk.ok else "")
            lines.append(self.t(ctx, "jobs_line", job_ref=job.job_ref or str(job.id)[:8],
                                design=job.design_category or "-", due=job.occasion_date or "-",
                                status=job.status or "-", risk_part=risk_part))
            if job.karigar_id:
                karigars[str(job.karigar_id)] = ctx.directory.name_of(str(job.karigar_id)) or "karigar"
        for karigar_id, name in karigars.items():
            cap = await self.tool(ctx, "capacity_check", {"karigar_id": karigar_id})
            if cap.ok:   # coarse level only: the wrapper strips everything else for jewellers
                lines.append(self.t(ctx, "capacity_jeweller", karigar=name,
                                    level_label=self.t(ctx, f"level_{cap.data.level}")))
        return await self.finalize(ctx, "\n".join(lines))

    async def draft_weight(self, ctx: AgentContext, payload: dict) -> AgentReply:
        res = await self.tool(ctx, "draft_entry", {
            "job_id": payload["job_id"], "entry_type": payload.get("entry_type", "ISSUE"),
            "value_mg": payload["weight_mg"], "purity_ppt": payload.get("purity_ppt"),
            "source": payload["source"], "confirmed_by_party_id": ctx.party.party_id})
        if not res.ok:
            return AgentReply(agent=self.name, status="ERROR", text=self.t(ctx, "draft_failed", code=res.error_code))
        return AgentReply(agent=self.name, status="DRAFTED",
                          text=self.t(ctx, "draft_weight_saved", job_ref=payload["job_ref"],
                                      weight_g=grams(payload["weight_mg"])))
