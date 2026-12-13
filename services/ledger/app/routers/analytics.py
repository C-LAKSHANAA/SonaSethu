"""Analytics and profile endpoints (owner: D; plan Task 3, contracts/openapi.yaml).

    GET /analytics/benchmark?job_id=      Panch: is this loss normal?
    GET /analytics/risk?job_id=           Muhurat: chance of missing the due date
    GET /analytics/capacity/{karigar_id}  capacity radar (a jeweller sees the level only)
    GET /profiles/{party_id}              Sona Patra, own profile only (sharing is a signed link, Task 4)

The router fetches data through A's repository, turns fine-gold numbers into basis points only with
packages/finegold, and calls the pure functions in app/analytics. It never reads SQL.

Wiring (A, in services/ledger/main.py; see docs/contract-requests/D-002.md):
    from app.routers import analytics
    app.include_router(analytics.router)
    app.dependency_overrides[analytics.get_analytics_repository] = lambda: your_repository
Until the repository is wired every endpoint answers 503 REPOSITORY_NOT_WIRED rather than guessing.

Repository methods used (duck-typed; D-002 lists the ones interfaces.py does not have yet):
    get_job_snapshot(job_id)                                   -> JobSnapshot + issued_gross_mg, or None
    get_closed_jobs(jeweller_id, karigar_id=None, category=None, limit=200) -> [JobSnapshot]
    get_job_plan(job_id)                                       -> JobPlanView, or None
    get_milestone_history(karigar_id, design_category, limit)  -> [MilestoneHistory]   (exists)
    get_open_jobs(karigar_id)                                  -> [OpenJob]            (exists)
    get_capacity_hours_per_week(karigar_id)                    -> int or None
    has_relationship(jeweller_id, karigar_id)                  -> bool
    get_dual_signed_events(party_id, role, event_types=None, limit=500) -> [DualSignedEvent + data]
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from app.analytics import (HistoryJob, JobPlan, PriorTable, ProfileEvent, Step, StepHistory, benchmark_loss,
                           capacity_signal, forecast_risk, trust_profile)
from app.routers.auth import TokenPayload, get_current_user
from app.security import can_read_analytics, can_read_job

router = APIRouter(tags=["Analytics"])

IST = timezone(timedelta(hours=5, minutes=30))
SHOP_PRIOR_PATH = Path(os.environ.get("SHOP_PRIOR_PATH", Path(__file__).resolve().parents[4] / "seed" / "shop_prior.json"))
JEWELLER_SIDE = ("jeweller_owner", "counter_staff")
KARIGAR_SIDE = ("karigar", "karigar_helper")
PROFILE_ROLES = ("karigar", "jeweller_owner")


# ------------------------------------------------------------------------------------------ dependencies


def get_analytics_repository() -> Any:
    """Overridden by A in main.py with the real repository. None means not wired yet (503)."""
    return None


def get_prior_table() -> Callable[[UUID], PriorTable]:
    """The signed shop-prior table for a jeweller. Until it is stored per shop, one file for all."""
    def load(_jeweller_id: UUID) -> PriorTable:
        return PriorTable.from_dict(json.loads(SHOP_PRIOR_PATH.read_text(encoding="utf-8")))
    return load


def get_today() -> date:
    return datetime.now(IST).date()


def loss_bp(fine_input_mg: int, fine_returned_mg: int) -> int:
    """Loss in basis points, only through packages/finegold. A gain is judged as zero loss."""
    from finegold import calculate_loss_bp
    return calculate_loss_bp(fine_input_mg, min(fine_returned_mg, fine_input_mg))


def error(status: int, code: str, message: str, **details: Any) -> JSONResponse:
    """Contract error body: {"error": {"code", "message", "details"}}."""
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "details": details}})


def _not_wired() -> JSONResponse:
    return error(503, "REPOSITORY_NOT_WIRED", "Analytics needs the ledger repository; it is not connected yet.")


def _forbidden(message: str) -> JSONResponse:
    return error(403, "FORBIDDEN", message)


def _uuid(v: Any) -> UUID:
    return v if isinstance(v, UUID) else UUID(str(v))


# ------------------------------------------------------------------------------------------ mapping (pure)


def history_job(s: Any) -> HistoryJob | None:
    """JobSnapshot -> HistoryJob, with loss and pending recovery in basis points via finegold."""
    if not s.issued_fine_mg or getattr(s, "issued_gross_mg", None) is None:
        return None
    returned = s.piece_fine_mg + s.scrap_fine_mg
    gross_loss = loss_bp(s.issued_fine_mg, returned)
    net_loss = loss_bp(s.issued_fine_mg, returned + s.pending_recoverable_mg)
    closed = s.returned_at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if s.returned_at else ""
    return HistoryJob(job_id=str(s.job_id), karigar_id=str(s.karigar_id), jeweller_id=str(s.jeweller_id),
                      design_category=s.design_category, technique=s.technique, weight_mg=s.issued_gross_mg,
                      purity_ppt=s.purity_ppt, loss_bp=gross_loss, pending_recoverable_bp=gross_loss - net_loss,
                      closed_at=closed)


def step_history(histories: Iterable[Any]) -> list[StepHistory]:
    """MilestoneHistory -> days each step took: the gap between consecutive confirmed milestones."""
    out: list[StepHistory] = []
    for h in histories:
        done = [m for m in h.milestones if m.get("actual_date")]
        done.sort(key=lambda m: str(m["actual_date"]))
        for prev, cur in zip(done, done[1:]):
            days = (date.fromisoformat(str(cur["actual_date"])[:10]) - date.fromisoformat(str(prev["actual_date"])[:10])).days
            out.append(StepHistory(h.design_category, h.technique, cur.get("name") or cur.get("milestone_name"), days))
    return out


def demand_next_7d(open_jobs: Iterable[Any], today: date) -> float:
    """Remaining hours due in the coming week: all of a job due within 7 days, a share of later ones."""
    total = 0.0
    for j in open_jobs:
        hours = float(j.estimated_remaining_hours or 0)
        days = (j.due_date - today).days if j.due_date else None
        total += hours if days is None or days <= 7 else hours * 7 / days
    return round(total, 2)


def profile_events(events: Iterable[Any]) -> list[ProfileEvent]:
    return [ProfileEvent(event_type=e.event_type, job_id=str(e.job_id),
                         dual_signed=bool(e.party_a_signed_at and e.party_b_signed_at), data=getattr(e, "data", None) or {})
            for e in events]


def risk_seed(job_id: UUID, today: date) -> int:
    """Same job, same day, same answer on every screen."""
    return int.from_bytes(hashlib.sha256(f"{job_id}:{today.isoformat()}".encode()).digest()[:8], "big")


# ------------------------------------------------------------------------------------------ access


def _may_read_job(user: TokenPayload, jeweller_id: Any, karigar_id: Any) -> bool:
    return can_read_analytics(user.role) and can_read_job(user.party_id, user.role, _uuid(jeweller_id), _uuid(karigar_id))


# ------------------------------------------------------------------------------------------ shared


async def compute_benchmark(repo: Any, snap: Any, prior_for: Callable[[UUID], PriorTable]) -> Any:
    """Benchmark for one returned job, or a contract error response. No access check here.
    Also used by the documents router, so the statement PDF shows the same band as the API."""
    current = history_job(snap)
    if current is None or snap.returned_at is None:
        return error(409, "NOT_RETURNED", "The piece has not been returned and signed yet, so there is no loss to judge.")
    closed = await repo.get_closed_jobs(snap.jeweller_id, None, None, 200)
    history = [h for h in (history_job(s) for s in closed) if h is not None]
    try:
        return benchmark_loss(current.design_category, current.weight_mg, current.loss_bp, history,
                              prior_for(snap.jeweller_id), technique=current.technique, purity_ppt=current.purity_ppt,
                              pending_recoverable_bp=current.pending_recoverable_bp, karigar_id=current.karigar_id,
                              jeweller_id=current.jeweller_id, job_id=current.job_id, closed_at=current.closed_at)
    except LookupError as e:
        return error(422, "NO_PRIOR_ROW", str(e), design_category=current.design_category, technique=current.technique)


async def profile_for(repo: Any, party_id: UUID, role: str) -> Any:
    events = await repo.get_dual_signed_events(party_id, role, None, 500)
    return trust_profile(role, profile_events(events))


# ------------------------------------------------------------------------------------------ endpoints


@router.get("/analytics/benchmark")
async def get_benchmark(job_id: UUID = Query(...), user: TokenPayload = Depends(get_current_user),
                        repo: Any = Depends(get_analytics_repository),
                        prior_for: Callable[[UUID], PriorTable] = Depends(get_prior_table)) -> Any:
    if repo is None:
        return _not_wired()
    snap = await repo.get_job_snapshot(job_id)
    if snap is None:
        return error(404, "JOB_NOT_FOUND", "No such job.", job_id=str(job_id))
    if not _may_read_job(user, snap.jeweller_id, snap.karigar_id):
        return _forbidden("Only the jeweller and the karigar on this job can see its benchmark.")
    b = await compute_benchmark(repo, snap, prior_for)
    if isinstance(b, JSONResponse):
        return b
    return b.to_dict(str(job_id))


@router.get("/analytics/risk")
async def get_risk(job_id: UUID = Query(...), user: TokenPayload = Depends(get_current_user),
                   repo: Any = Depends(get_analytics_repository), today: date = Depends(get_today)) -> Any:
    if repo is None:
        return _not_wired()
    plan = await repo.get_job_plan(job_id)
    if plan is None:
        return error(404, "JOB_NOT_FOUND", "No such job.", job_id=str(job_id))
    if not _may_read_job(user, plan.jeweller_id, plan.karigar_id):
        return _forbidden("Only the jeweller and the karigar on this job can see its risk.")
    if plan.due_date is None:
        return error(409, "NO_DUE_DATE", "This job has no due date yet.")
    histories = await repo.get_milestone_history(plan.karigar_id, plan.design_category, 50)
    open_jobs = await repo.get_open_jobs(plan.karigar_id)
    capacity = await repo.get_capacity_hours_per_week(plan.karigar_id)
    load = max(1.0, demand_next_7d(open_jobs, today) / capacity) if capacity else 1.0
    job_plan = JobPlan(job_id=str(job_id), design_category=plan.design_category, technique=plan.technique,
                       due_date=plan.due_date,
                       remaining=tuple(Step(m["milestone_name"], int(m["template_days"])) for m in plan.remaining))
    r = forecast_risk(job_plan, step_history(histories), load, today, seed=risk_seed(job_id, today))
    return r.to_dict()


@router.get("/analytics/capacity/{karigar_id}")
async def get_capacity(karigar_id: UUID, user: TokenPayload = Depends(get_current_user),
                       repo: Any = Depends(get_analytics_repository), today: date = Depends(get_today)) -> Any:
    if repo is None:
        return _not_wired()
    if not can_read_analytics(user.role):
        return _forbidden("This role cannot read capacity.")
    is_self = user.role == "karigar" and _uuid(user.party_id) == karigar_id
    if not is_self:
        if user.role not in JEWELLER_SIDE or not await repo.has_relationship(_uuid(user.party_id), karigar_id):
            return _forbidden("Only the karigar, or a jeweller he works with, can see his capacity.")
    capacity = await repo.get_capacity_hours_per_week(karigar_id)
    if not capacity:
        return error(409, "CAPACITY_NOT_SET", "The karigar has not set his weekly hours yet.")
    signal = capacity_signal(demand_next_7d(await repo.get_open_jobs(karigar_id), today), capacity)
    return signal.to_dict() if is_self else signal.for_jeweller()


@router.get("/profiles/{party_id}")
async def get_profile(party_id: UUID, user: TokenPayload = Depends(get_current_user),
                      repo: Any = Depends(get_analytics_repository)) -> Any:
    if repo is None:
        return _not_wired()
    if _uuid(user.party_id) != party_id:
        return _forbidden("A profile is shared only by its owner, through a Sona Patra link.")
    if user.role not in PROFILE_ROLES:
        return error(404, "NO_PROFILE", "Profiles exist for karigars and jewellers.")
    return (await profile_for(repo, party_id, user.role)).to_dict(str(party_id))
