"""Saathi: the karigar's own agent. Works only for karigars (and their helpers)."""
from __future__ import annotations

from ..intake.readback import grams, rupees
from ..tools.gateway import KARIGAR_ROLES
from .base import AgentContext, AgentReply, BaseAgent


class Saathi(BaseAgent):
    name = "saathi"

    def serves(self, role: str) -> bool:
        return role in KARIGAR_ROLES

    async def balance(self, ctx: AgentContext) -> AgentReply:
        res = await self.tool(ctx, "read_my_account")
        if not res.ok:
            return self.tool_failure(ctx, res)
        account = res.data
        if not account.balances_by_jeweller:
            return await self.finalize(ctx, self.t(ctx, "balance_empty"))
        lines = [self.t(ctx, "balance_header")]
        facts = []
        for b in account.balances_by_jeweller:
            name = b.jeweller_name or ctx.directory.name_of(str(b.jeweller_id)) or "-"
            lines.append(self.t(ctx, "balance_line", jeweller=name, metal_g=grams(b.metal_balance_mg),
                                money_rs=rupees(b.money_balance_paise)))
            facts.append({"jeweller": name, "metal_balance_mg": b.metal_balance_mg,
                          "money_balance_paise": b.money_balance_paise})
        lines.append(self.t(ctx, "balance_source"))
        return await self.finalize(ctx, "\n".join(lines), {"balances": facts})

    async def dues(self, ctx: AgentContext) -> AgentReply:
        res = await self.tool(ctx, "read_my_account")
        if not res.ok:
            return self.tool_failure(ctx, res)
        owed = [b for b in res.data.balances_by_jeweller if b.money_balance_paise > 0]
        if not owed:
            return await self.finalize(ctx, self.t(ctx, "dues_none"))
        lines = [self.t(ctx, "dues_header")]
        for b in owed:
            name = b.jeweller_name or ctx.directory.name_of(str(b.jeweller_id)) or "-"
            lines.append(self.t(ctx, "dues_line", jeweller=name, money_rs=rupees(b.money_balance_paise)))
        return await self.finalize(ctx, "\n".join(lines), {"owed": [b.model_dump(mode="json") for b in owed]})

    async def capacity(self, ctx: AgentContext) -> AgentReply:
        karigar_id = ctx.party.karigar_id if ctx.party.role == "karigar_helper" else ctx.party.party_id
        res = await self.tool(ctx, "capacity_check", {"karigar_id": karigar_id})
        if not res.ok:
            return self.tool_failure(ctx, res)
        cap = res.data
        text = self.t(ctx, "capacity_karigar", level_label=self.t(ctx, f"level_{cap.level}"),
                      utilisation=cap.utilisation_pct if cap.utilisation_pct is not None else "-")
        return await self.finalize(ctx, text, cap.model_dump())

    async def draft_weight(self, ctx: AgentContext, payload: dict) -> AgentReply:
        res = await self.tool(ctx, "draft_entry", {
            "job_id": payload["job_id"], "entry_type": payload.get("entry_type", "RETURN_PIECE"),
            "value_mg": payload["weight_mg"], "purity_ppt": payload.get("purity_ppt"),
            "source": payload["source"], "confirmed_by_party_id": ctx.party.party_id})
        if not res.ok:
            return AgentReply(agent=self.name, status="ERROR",
                              text=self.t(ctx, "draft_failed", code=res.error_code))
        return AgentReply(agent=self.name, status="DRAFTED",
                          text=self.t(ctx, "draft_weight_saved", job_ref=payload["job_ref"],
                                      weight_g=grams(payload["weight_mg"])))
