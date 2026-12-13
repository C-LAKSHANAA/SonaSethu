"""forecast_risk: Monte Carlo over the remaining milestones, from the karigar's own history."""
from __future__ import annotations

from datetime import date

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from .. import JobPlan, Step, StepHistory, forecast_risk
from ..risk import MIN_HISTORY

TODAY = date(2026, 12, 14)


def plan(due: date, steps=(("setting", 3), ("polishing", 2), ("hallmarking", 2))) -> JobPlan:
    return JobPlan(job_id="J", design_category="necklace", technique="handmade", due_date=due,
                   remaining=tuple(Step(n, d) for n, d in steps))


def history(name: str, days: list[int]) -> list[StepHistory]:
    return [StepHistory("necklace", "handmade", name, d) for d in days]


def test_plenty_of_time_is_green():
    r = forecast_risk(plan(date(2027, 1, 30)), [], 1.0, TODAY, seed=1)
    assert r.p_late == 0.0 and r.level == "GREEN"
    assert TODAY < r.expected_finish < date(2027, 1, 30)


def test_no_time_is_red():
    r = forecast_risk(plan(date(2026, 12, 16)), [], 1.0, TODAY, seed=1)
    assert r.p_late == 1.0 and r.level == "RED"


def test_due_date_already_passed_is_late_for_certain():
    r = forecast_risk(plan(date(2026, 12, 1)), [], 1.0, TODAY, seed=1)
    assert r.p_late == 1.0


def test_nothing_left_finishes_today():
    r = forecast_risk(plan(date(2026, 12, 20), steps=()), [], 1.0, TODAY, seed=1)
    assert r.p_late == 0.0 and r.expected_finish == TODAY


def test_same_seed_same_answer():
    a = forecast_risk(plan(date(2026, 12, 22)), [], 1.2, TODAY, seed=7)
    b = forecast_risk(plan(date(2026, 12, 22)), [], 1.2, TODAY, seed=7)
    assert a == b


@pytest.mark.parametrize("p,level", [(0.30, "GREEN"), (0.31, "AMBER"), (0.60, "AMBER"), (0.61, "RED")])
def test_levels(p, level):
    from ..risk import level_of
    assert level_of(p) == level


def test_own_history_replaces_the_template_once_there_is_enough():
    slow = history("setting", [6, 6, 7, 6])  # he takes about 6 days, the template says 3
    assert len(slow) >= MIN_HISTORY
    due = date(2026, 12, 22)  # 8 days: enough for 3+2+2, not for 6+2+2
    fast = forecast_risk(plan(due), [], 1.0, TODAY, seed=3)
    own = forecast_risk(plan(due), slow, 1.0, TODAY, seed=3)
    assert own.p_late > fast.p_late
    assert any("Setting usually takes 6 days" in d for d in own.drivers)


def test_short_history_uses_the_template():
    two = history("setting", [9, 9])
    a = forecast_risk(plan(date(2026, 12, 22)), two, 1.0, TODAY, seed=3)
    b = forecast_risk(plan(date(2026, 12, 22)), [], 1.0, TODAY, seed=3)
    assert a.p_late == b.p_late


def test_other_design_types_are_not_used():
    other = [StepHistory("bangle", "cast", "setting", 9)] * 5
    a = forecast_risk(plan(date(2026, 12, 22)), other, 1.0, TODAY, seed=3)
    b = forecast_risk(plan(date(2026, 12, 22)), [], 1.0, TODAY, seed=3)
    assert a.p_late == b.p_late


def test_load_driver_is_coarse():
    r = forecast_risk(plan(date(2026, 12, 23)), [], 1.4, TODAY, seed=2)
    assert any("Other work is due" in d for d in r.drivers)
    for d in r.drivers:  # shown to the jeweller as well: no hours or percentages
        assert "%" not in d and "hour" not in d.lower(), d


def test_to_dict_matches_openapi():
    d = forecast_risk(plan(date(2026, 12, 23)), [], 1.0, TODAY, seed=2).to_dict()
    assert {"p_late", "expected_finish", "drivers"} <= set(d)
    assert isinstance(d["p_late"], float) and isinstance(d["expected_finish"], str)


def test_bad_inputs():
    with pytest.raises(ValueError):
        forecast_risk(plan(date(2026, 12, 23)), [], 0, TODAY)
    with pytest.raises(ValueError):
        forecast_risk(plan(date(2026, 12, 23)), [], 1.0, TODAY, n_sims=0)


@settings(max_examples=60, deadline=None)
@given(st.floats(min_value=0.5, max_value=3.0), st.floats(min_value=0.0, max_value=1.0), st.integers(0, 40),
       st.integers(0, 10_000))
def test_more_load_or_less_time_never_lowers_risk(load, extra, due_in, seed):
    p = plan(date.fromordinal(TODAY.toordinal() + due_in))
    a = forecast_risk(p, [], load, TODAY, n_sims=200, seed=seed)
    b = forecast_risk(p, [], load + extra, TODAY, n_sims=200, seed=seed)  # same random draws, more load
    assert 0.0 <= a.p_late <= b.p_late <= 1.0
    c = forecast_risk(plan(date.fromordinal(TODAY.toordinal() + due_in + 3)), [], load, TODAY, n_sims=200, seed=seed)
    assert c.p_late <= a.p_late
