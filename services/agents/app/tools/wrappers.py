"""Ledger tool wrappers: one function per tool, each a thin typed HTTP call.

ENDPOINT STATUS (checked against contracts/openapi.yaml on feat/contract-day):
  VERIFIED  = path and method exist in the contract.
  PROPOSED  = no contract endpoint yet; see services/agents/docs/contract-proposals.md.
              Calls return NOT_FOUND from the real ledger until Person A adds them.

There is deliberately NO wrapper for /attestations, /settlements/{id}/attest,
/milestones/{id}/confirm, /payments/*, /captures or any lock: agents cannot sign,
lock, confirm, capture a human's reading or move money, and no code path here
can call those endpoints. The ledger enforces the same rule server-side.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Literal

from pydantic import BaseModel

from . import schemas as s
from .client import LedgerClient


@dataclass(frozen=True)
class ToolContext:
    party_id: str                 # the human the agent is working for
    role: str                     # that human's role (karigar, jeweller_owner, ...)
    agent: str                    # agent name making the call
    idempotency_key: str | None = None


@dataclass(frozen=True)
class ToolDef:
    name: str
    method: Literal["GET", "POST"]
    path: str
    kind: Literal["read", "draft", "remind"]
    verified: bool
    input_model: type[BaseModel] | None
    fn: Callable[[LedgerClient, ToolContext, Any], Awaitable[Any]]
    description: str


# ------------------------------------------------------------------ reads
async def read_job(c: LedgerClient, ctx: ToolContext, a: s.JobIdIn) -> s.Job:
    return s.Job.model_validate(await c.request("GET", f"/jobs/{a.job_id}", on_behalf_of=ctx.party_id))


async def list_jobs(c: LedgerClient, ctx: ToolContext, a: None) -> list[s.Job]:
    data = await c.request("GET", "/jobs", on_behalf_of=ctx.party_id)
    return [s.Job.model_validate(j) for j in (data or [])]


async def find_job_by_ref(c: LedgerClient, ctx: ToolContext, a: s.JobRefIn) -> s.Job | None:
    """Resolve 'J-1042' to a job the caller may see. Uses GET /jobs and the
    proposed ``job_ref`` field (P-4); never guesses when it is absent."""
    for job in await list_jobs(c, ctx, None):
        if job.job_ref == a.job_ref:
            return job
    return None


async def read_my_account(c: LedgerClient, ctx: ToolContext, a: None) -> s.Account:
    return s.Account.model_validate(await c.request("GET", "/me/account", on_behalf_of=ctx.party_id))


async def read_draft(c: LedgerClient, ctx: ToolContext, a: s.EntryIdIn) -> s.Entry:
    return s.Entry.model_validate(await c.request("GET", f"/entries/{a.entry_id}", on_behalf_of=ctx.party_id))


async def capacity_check(c: LedgerClient, ctx: ToolContext, a: s.KarigarIdIn) -> s.Capacity:
    data = await c.request("GET", f"/analytics/capacity/{a.karigar_id}", on_behalf_of=ctx.party_id)
    cap = s.Capacity.model_validate(data)
    # Privacy: anyone other than the karigar himself gets the coarse level only.
    if not (ctx.role == "karigar" and str(a.karigar_id) == ctx.party_id):
        return s.Capacity(level=cap.level)
    return cap


async def get_benchmark(c: LedgerClient, ctx: ToolContext, a: s.JobIdIn) -> s.Benchmark:
    return s.Benchmark.model_validate(await c.request("GET", "/analytics/benchmark",
                                                      params={"job_id": str(a.job_id)}, on_behalf_of=ctx.party_id))


async def get_risk(c: LedgerClient, ctx: ToolContext, a: s.JobIdIn) -> s.RiskForecast:
    return s.RiskForecast.model_validate(await c.request("GET", "/analytics/risk",
                                                         params={"job_id": str(a.job_id)},
                                                         on_behalf_of=ctx.party_id))


async def build_evidence_pack(c: LedgerClient, ctx: ToolContext, a: s.DisputeIdIn) -> bytes:
    """The PDF is compiled by Person D's documents module; the agent only fetches it."""
    return await c.request("GET", f"/disputes/{a.dispute_id}/pack", on_behalf_of=ctx.party_id, expect="bytes")


async def analysis_summary(c: LedgerClient, ctx: ToolContext, a: s.JobIdIn) -> s.AnalysisSummary:
    """PROPOSED P-8 (Person A): read-only mass balance computed by the ledger (finegold). POST only carries the
    job id; the ledger changes nothing. Replaces POST /settlements/draft, which is a
    settle operation and is forbidden to agent tokens."""
    return s.AnalysisSummary.model_validate(
        await c.request("POST", "/analysis/summary", json={"job_id": str(a.job_id)}, on_behalf_of=ctx.party_id))


async def read_settlements(c: LedgerClient, ctx: ToolContext, a: s.SettlementReadIn) -> list[s.SettlementRow]:
    data = await c.request("GET", "/settlements/read", params={"job_id": str(a.job_id)},
                           on_behalf_of=ctx.party_id)
    return [s.SettlementRow.model_validate(row) for row in (data or {}).get("items", [])]


# ----------------------------------------------------------------- drafts


async def draft_milestone(c: LedgerClient, ctx: ToolContext, a: s.DraftMilestoneIn) -> s.DraftCreated:
    """Creates a DRAFT only; the karigar still confirms it (POST /milestones/{id}/confirm is human-only)."""
    return s.DraftCreated.model_validate(
        await c.request("POST", "/milestones/draft", on_behalf_of=ctx.party_id, idempotency_key=ctx.idempotency_key,
                        json={"job_id": str(a.job_id), "milestone_name": a.milestone_name,
                              "actual_date": a.actual_date}))


async def draft_entry(c: LedgerClient, ctx: ToolContext, a: s.DraftEntryIn) -> s.DraftCreated:
    """PROPOSED P-1: POST /entries/draft. Creates a DRAFT reading that the person
    confirmed by read-back; it never counts as a Do-Kaanta capture or a signature."""
    return s.DraftCreated.model_validate(
        await c.request("POST", "/entries/draft", on_behalf_of=ctx.party_id, idempotency_key=ctx.idempotency_key,
                        json=a.model_dump(mode="json")))


async def send_reminder(c: LedgerClient, ctx: ToolContext, a: s.ReminderIn) -> dict[str, Any]:
    """PROPOSED P-1: POST /jobs/{id}/remind. The ledger records the reminder and
    decides who may receive it; the agent never picks recipients itself."""
    return await c.request("POST", f"/jobs/{a.job_id}/remind", on_behalf_of=ctx.party_id,
                           idempotency_key=ctx.idempotency_key,
                           json={"reminder_type": a.reminder_type, "message": a.message})


TOOLS: dict[str, ToolDef] = {t.name: t for t in [
    ToolDef("read_job", "GET", "/jobs/{id}", "read", True, s.JobIdIn, read_job, "Read one job"),
    ToolDef("list_jobs", "GET", "/jobs", "read", True, None, list_jobs, "List jobs visible to the principal"),
    ToolDef("find_job_by_ref", "GET", "/jobs", "read", False, s.JobRefIn, find_job_by_ref,
            "Resolve a job code like J-1042 (needs job_ref field, P-4)"),
    ToolDef("read_my_account", "GET", "/me/account", "read", True, None, read_my_account,
            "Karigar balances with every jeweller"),
    ToolDef("read_draft", "GET", "/entries/{id}", "read", True, s.EntryIdIn, read_draft, "Read one entry"),
    ToolDef("capacity_check", "GET", "/analytics/capacity/{karigar_id}", "read", True, s.KarigarIdIn,
            capacity_check, "Karigar load (full for himself, coarse level for others)"),
    ToolDef("get_benchmark", "GET", "/analytics/benchmark", "read", True, s.JobIdIn, get_benchmark,
            "FairLoss band for a job"),
    ToolDef("get_risk", "GET", "/analytics/risk", "read", True, s.JobIdIn, get_risk, "Slippage forecast"),
    ToolDef("build_evidence_pack", "GET", "/disputes/{id}/pack", "read", True, s.DisputeIdIn,
            build_evidence_pack, "Dispute evidence pack PDF"),
    ToolDef("analysis_summary", "POST", "/analysis/summary", "read", False, s.JobIdIn, analysis_summary,
            "Read-only mass balance for a job, computed by the ledger (P-8: not in contracts/ yet)"),
    ToolDef("read_settlements", "GET", "/settlements/read", "read", False, s.SettlementReadIn, read_settlements,
            "Settlement rows for a job (rate, labour, status) (P-8: not in contracts/ yet)"),
    ToolDef("draft_milestone", "POST", "/milestones/draft", "draft", True, s.DraftMilestoneIn, draft_milestone,
            "Draft a milestone update (needs human confirmation)"),
    ToolDef("draft_entry", "POST", "/entries/draft", "draft", False, s.DraftEntryIn, draft_entry,
            "Draft a weight reading the person confirmed (P-1)"),
    ToolDef("send_reminder", "POST", "/jobs/{id}/remind", "remind", False, s.ReminderIn, send_reminder,
            "Ask the ledger to send a reminder (P-1)"),
]}

# Operations that are always forbidden to agents (attest, lock, confirm_payment,
# settle, create_job) and the path segments / paths that perform them.
FORBIDDEN_OPERATIONS = ("attest", "lock", "confirm_payment", "settle", "create_job")
FORBIDDEN_PATH_SEGMENTS = frozenset({"attest", "attestations", "lock", "confirm", "payments", "captures", "assay",
                                     "settle", "resolve", "release", "approve", "sign"})
FORBIDDEN_PATHS = frozenset({"/settlements/draft", "/jobs", "/jobs/draft"})   # forbidden as writes
# POSTs that only read (the body carries the query); everything else that is not GET must be a draft/remind.
READ_ONLY_POSTS = frozenset({"/analysis/summary"})
# Kept for backwards compatibility with older tests and docs.
FORBIDDEN_PATH_MARKERS = ("/attest", "/lock", "/confirm", "/payments", "/captures", "/assay")


def assert_no_protected_tools() -> None:
    for t in TOOLS.values():
        if t.kind not in ("read", "draft", "remind"):
            raise AssertionError(f"tool {t.name} has kind {t.kind}")
        if t.method != "GET" and t.path not in READ_ONLY_POSTS and not (
                t.path.endswith("/draft") or t.path.endswith("/remind")):
            raise AssertionError(f"tool {t.name} writes to {t.path}")
        if t.kind == "read" and t.method != "GET" and t.path not in READ_ONLY_POSTS:
            raise AssertionError(f"read tool {t.name} uses {t.method}")
        segments = {seg for seg in t.path.lower().split("/") if seg}
        if segments & FORBIDDEN_PATH_SEGMENTS or (t.method != "GET" and t.path in FORBIDDEN_PATHS):
            raise AssertionError(f"tool {t.name} reaches protected path {t.path}")


assert_no_protected_tools()
