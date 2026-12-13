"""Muhurat: chance of missing the due date (design doc 5.6, plan Task 2).

Pure function. For each remaining milestone, draw a duration in days: from the karigar's own history
for this design type and step when there are at least 3 past durations (bootstrap), otherwise from a
right-skewed triangular around the template (0.75x, 1x, 1.75x). Multiply by load_factor (his demand
divided by his capacity for the period, 1.0 when normal), add up, and compare with the due date.

Every simulation draws the same random numbers whatever the load or due date, so with a fixed seed
more load or less time can never lower the risk (a test checks this).

Drivers are shown to both sides, so they never contain hours, percentages or other jewellers' work.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, timedelta
from math import ceil
from typing import Any, Sequence

MIN_HISTORY = 3
TRI_LOW, TRI_HIGH = 0.75, 1.75
AMBER, RED = 0.30, 0.60


@dataclass(frozen=True)
class Step:
    name: str
    template_days: int


@dataclass(frozen=True)
class JobPlan:
    job_id: str
    design_category: str
    technique: str
    due_date: date
    remaining: tuple[Step, ...]


@dataclass(frozen=True)
class StepHistory:
    """How many calendar days this karigar took for one step of a past job (from confirmed milestones)."""
    design_category: str
    technique: str
    milestone_name: str
    days: int


@dataclass(frozen=True)
class RiskForecast:
    job_id: str
    p_late: float
    expected_finish: date
    due_date: date
    level: str  # GREEN, AMBER (> 0.30), RED (> 0.60)
    drivers: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        """GET /analytics/risk response; `level` is requested from A as G22."""
        return {"p_late": self.p_late, "expected_finish": self.expected_finish.isoformat(),
                "drivers": list(self.drivers), "level": self.level}


def level_of(p_late: float) -> str:
    return "RED" if p_late > RED else "AMBER" if p_late > AMBER else "GREEN"


def _median_int(xs: list[int]) -> int:
    s = sorted(xs)
    return s[len(s) // 2]


def forecast_risk(job_plan: JobPlan, milestone_history: Sequence[StepHistory], load_factor: float, today: date,
                  n_sims: int = 1000, seed: int | None = None) -> RiskForecast:
    if not load_factor > 0:
        raise ValueError("load_factor must be positive")
    if n_sims < 1:
        raise ValueError("n_sims must be at least 1")
    own: dict[str, list[int]] = {}
    for h in milestone_history:
        if h.design_category == job_plan.design_category and h.technique == job_plan.technique and h.days >= 0:
            own.setdefault(h.milestone_name, []).append(h.days)
    use_own = {s.name: own[s.name] for s in job_plan.remaining if len(own.get(s.name, [])) >= MIN_HISTORY}

    rng = random.Random(seed)
    totals: list[int] = []
    for _ in range(n_sims):
        work = 0.0
        for s in job_plan.remaining:
            if s.name in use_own:
                work += rng.choice(use_own[s.name])
            else:
                t = s.template_days
                work += rng.triangular(TRI_LOW * t, TRI_HIGH * t, t) if t > 0 else 0.0
        totals.append(ceil(round(work * load_factor, 9)))  # round first so 7.0000000001 is 7 days

    days_left = (job_plan.due_date - today).days
    late = sum(1 for t in totals if t > days_left)
    p_late = round(late / n_sims, 2)
    typical = _median_int(totals)
    finish = today + timedelta(days=typical)

    drivers: list[str] = []
    if days_left < 0:
        drivers.append(f"The due date passed {-days_left} day{'s' if days_left != -1 else ''} ago.")
    elif typical > days_left:
        drivers.append(f"{days_left} day{'s are' if days_left != 1 else ' is'} left before the due date; "
                       f"the remaining steps usually take about {typical} days.")
    slow = sorted(((_median_int(use_own[s.name]) - s.template_days, s) for s in job_plan.remaining
                   if s.name in use_own and _median_int(use_own[s.name]) > s.template_days), key=lambda x: (-x[0], x[1].name))
    for _, s in slow[:2]:
        m = _median_int(use_own[s.name])
        drivers.append(f"{s.name.capitalize()} usually takes {m} days for this design type; the plan allows {s.template_days}.")
    if load_factor > 1.0:
        drivers.append("Other work is due in the same period, so each step is expected to take longer.")
    if not drivers:
        lead = "Little spare time" if level_of(p_late) != "GREEN" else "On pace"
        drivers.append(f"{lead}: the remaining steps usually take about {typical} days, with {days_left} left.")
    return RiskForecast(job_id=job_plan.job_id, p_late=p_late, expected_finish=finish, due_date=job_plan.due_date,
                        level=level_of(p_late), drivers=tuple(drivers))
