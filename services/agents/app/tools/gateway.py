"""Tool gateway: the only way an agent can reach the ledger.

Enforced in code (never only in a prompt):
1. per-agent allowlist (AGENT_TOOLS);
2. per-role allowlist: an agent works for one kind of principal
   (Saathi only for karigars, Munim only for jewellers);
3. input validation with the tool's Pydantic model;
4. every call is recorded for the audit log.

The allowlist follows the agent responsibilities in the design document
(sections 5.1-5.10). Section 6.2 ("tools per agent") is referenced by the plan
but was not part of the PDF we received; reconcile when it is available.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from pydantic import ValidationError

from .client import LedgerClient, LedgerError
from .schemas import ToolResult
from .wrappers import TOOLS, ToolContext

log = logging.getLogger(__name__)

AGENT_TOOLS: dict[str, frozenset[str]] = {
    "intake": frozenset(),            # parses only; drafts happen after human confirmation via Saathi/Munim
    "manager": frozenset(),           # routes only
    "saathi": frozenset({"read_my_account", "list_jobs", "read_job", "find_job_by_ref", "read_draft",
                         "draft_entry", "draft_milestone", "capacity_check", "get_risk", "get_benchmark",
                         "build_evidence_pack", "send_reminder"}),
    # No tool may create a job or a settlement: create_job and settle are forbidden to agents.
    "munim": frozenset({"list_jobs", "read_job", "find_job_by_ref", "read_draft",
                        "draft_entry", "send_reminder", "capacity_check", "get_risk",
                        "analysis_summary", "read_settlements"}),
    "muhurat": frozenset({"list_jobs", "read_job", "find_job_by_ref", "capacity_check", "get_risk",
                          "draft_milestone", "send_reminder"}),
    "hisaab": frozenset({"read_job", "find_job_by_ref", "read_draft", "analysis_summary",
                         "read_settlements", "get_benchmark"}),
    "panch": frozenset({"read_job", "find_job_by_ref", "read_draft", "get_benchmark", "build_evidence_pack"}),
}

KARIGAR_ROLES = frozenset({"karigar", "karigar_helper"})
JEWELLER_ROLES = frozenset({"jeweller_owner", "counter_staff"})

# Which principals each agent may act for.
AGENT_PRINCIPALS: dict[str, frozenset[str]] = {
    "saathi": KARIGAR_ROLES,
    "munim": JEWELLER_ROLES,
    "muhurat": KARIGAR_ROLES | JEWELLER_ROLES,
    "hisaab": KARIGAR_ROLES | JEWELLER_ROLES,
    "panch": KARIGAR_ROLES | JEWELLER_ROLES,
    "intake": KARIGAR_ROLES | JEWELLER_ROLES,
    "manager": KARIGAR_ROLES | JEWELLER_ROLES,
}

# A helper may read and draft for the karigar, but tools that speak *for* the
# karigar to jewellers (reminders) stay with the karigar himself.
HELPER_BLOCKED_TOOLS = frozenset({"send_reminder"})


class ToolNotAllowed(Exception):
    pass


@dataclass
class ToolCallRecord:
    tool: str
    ok: bool
    error_code: str | None = None


@dataclass
class ToolGateway:
    client: LedgerClient
    calls: list[ToolCallRecord] = field(default_factory=list)

    def check_allowed(self, agent: str, tool: str, role: str) -> None:
        if tool not in TOOLS:
            raise ToolNotAllowed(f"unknown tool {tool!r}")
        if tool not in AGENT_TOOLS.get(agent, frozenset()):
            raise ToolNotAllowed(f"agent {agent!r} may not use {tool!r}")
        if role not in AGENT_PRINCIPALS.get(agent, frozenset()):
            raise ToolNotAllowed(f"agent {agent!r} does not work for role {role!r}")
        if role == "karigar_helper" and tool in HELPER_BLOCKED_TOOLS:
            raise ToolNotAllowed(f"a helper may not use {tool!r}")

    async def call(self, ctx: ToolContext, tool: str, args: dict[str, Any] | None = None) -> ToolResult:
        self.check_allowed(ctx.agent, tool, ctx.role)    # raises: a programming error, never a user one
        spec = TOOLS[tool]
        try:
            parsed = spec.input_model.model_validate(args or {}) if spec.input_model else None
        except ValidationError as exc:
            self.calls.append(ToolCallRecord(tool, False, "VALIDATION_ERROR"))
            return ToolResult(tool=tool, ok=False, error_code="VALIDATION_ERROR",
                              error_message=str(exc.errors()[0].get("msg", "invalid input")),
                              verified_endpoint=spec.verified)
        try:
            data = await spec.fn(self.client, ctx, parsed)
        except LedgerError as exc:
            self.calls.append(ToolCallRecord(tool, False, exc.code))
            return ToolResult(tool=tool, ok=False, error_code=exc.code, error_message=exc.message,
                              verified_endpoint=spec.verified)
        except ValidationError:
            # The ledger answered with data that does not match the contract: never pass it on.
            self.calls.append(ToolCallRecord(tool, False, "BAD_RESPONSE"))
            return ToolResult(tool=tool, ok=False, error_code="BAD_RESPONSE",
                              error_message="ledger response did not match the contract",
                              verified_endpoint=spec.verified)
        self.calls.append(ToolCallRecord(tool, True))
        return ToolResult(tool=tool, ok=True, data=data, verified_endpoint=spec.verified)

    def drain_calls(self) -> list[ToolCallRecord]:
        calls, self.calls = self.calls, []
        return calls
