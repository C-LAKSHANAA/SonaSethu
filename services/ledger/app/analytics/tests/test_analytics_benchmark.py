"""benchmark_loss: shrinkage toward the shop prior, empirical quantiles from 20 jobs, CUSUM pattern."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from .. import HistoryJob, PriorTable, benchmark_loss
from ..benchmark import EMPIRICAL_MIN_N, K_SHRINK

REPO = Path(__file__).resolve().parents[5]
PRIOR = PriorTable.from_dict(json.loads((REPO / "seed" / "shop_prior.json").read_text(encoding="utf-8")))
BLAME = ("theft", "steal", "cheat", "fraud", "suspicious", "dishonest", "liar", "blame", "karigar", "jeweller")


def hist(i: int, loss_bp: int, *, cat="necklace", tech="handmade", w=100000, ppt=916, k="K1", j="J1", pending=0,
         day: int | None = None) -> HistoryJob:
    return HistoryJob(job_id=f"00000000-0000-4000-8000-{i:012d}", karigar_id=k, jeweller_id=j, design_category=cat,
                      technique=tech, weight_mg=w, purity_ppt=ppt, loss_bp=loss_bp, pending_recoverable_bp=pending,
                      closed_at=f"2026-{1 + (day if day is not None else i) // 28:02d}-{1 + (day if day is not None else i) % 28:02d}T10:00:00Z")


def j1042(history=(), **kw):
    args = dict(technique="handmade", purity_ppt=916, karigar_id="K1", jeweller_id="J1")
    args.update(kw)
    return benchmark_loss("necklace", 100000, 330, list(history), PRIOR, **args)


# ------------------------------------------------------------------ golden


def test_golden_j1042_is_borderline_with_the_shop_prior():
    b = j1042()
    assert b.band == "BORDERLINE"
    assert (b.expected_low_bp, b.expected_high_bp) == (190, 310)  # mean 250 -/+ sd 60
    assert b.actual_loss_bp == 330
    assert b.upper_bp == 349  # 250 + 1.645 * 60 = 348.7
    assert b.pattern_flag is False and b.n_signed == 0 and b.method == "PRIOR"
    assert b.comparables == ()


def test_golden_reasons_point_at_numbers():
    b = j1042()
    text = " ".join(b.reasons)
    assert "3.30%" in text and "1.90%" in text and "3.10%" in text and "3.49%" in text
    assert "handmade necklaces of 60–120 g in 22K" in b.reasons[0]
    assert "no signed jobs of this kind yet" in text
    assert "Borderline" in text
    assert "refiner" in text  # suggests sending dust, since no pending recovery was booked


def test_to_dict_matches_openapi_benchmark_result():
    d = j1042().to_dict("631c2df0-b3da-4524-856a-8b03be4f5405")
    assert set(d) == {"job_id", "band", "expected_low_bp", "expected_high_bp", "actual_loss_bp", "comparables",
                      "reasons", "pattern_flag"}
    assert all(type(d[k]) is int for k in ("expected_low_bp", "expected_high_bp", "actual_loss_bp"))


# ------------------------------------------------------------------ bands


@pytest.mark.parametrize("loss,band", [(250, "NORMAL"), (310, "NORMAL"), (311, "BORDERLINE"), (348, "BORDERLINE"),
                                       (349, "BORDERLINE"), (350, "NEEDS_REVIEW"), (500, "NEEDS_REVIEW"), (0, "NORMAL")])
def test_prior_phase_bands(loss, band):
    b = benchmark_loss("necklace", 100000, loss, [], PRIOR, technique="handmade", purity_ppt=916)
    assert b.band == band, (loss, b.upper_bp)


def test_pending_recovery_is_subtracted_before_judging():
    b = j1042(pending_recoverable_bp=40)  # 3.30% - 0.40% = 2.90%
    assert b.actual_loss_bp == 290 and b.band == "NORMAL"
    assert any("0.40%" in r and "3.30%" in r for r in b.reasons)


def test_shrinkage_moves_toward_history_with_k5():
    # 5 signed jobs averaging 3.00%: mean = (5*300 + 5*250) / 10 = 275
    h = [hist(i, x) for i, x in enumerate([290, 300, 310, 300, 300])]
    b = j1042(h)
    assert b.n_signed == 5 and b.method == "BLENDED" and K_SHRINK == 5
    mid = (b.expected_low_bp + b.expected_high_bp) / 2
    assert mid == 275
    # spread blends too: observed sd 7.07, prior 60 -> (5*7.07 + 5*60)/10 = 33.5
    assert b.expected_high_bp - 275 in (33, 34)


def test_only_like_jobs_are_comparables():
    h = [hist(1, 300), hist(2, 300, cat="ring"), hist(3, 300, tech="cast"), hist(4, 300, w=20000), hist(5, 300, ppt=750)]
    b = j1042(h)
    assert [c.job_id for c in b.comparables] == [h[0].job_id]
    assert b.n_signed == 1


def test_comparables_are_nearest_in_weight_and_capped():
    h = [hist(i, 250, w=60000 + i * 5000) for i in range(12)]
    b = j1042(h)
    assert len(b.comparables) == 5
    ws = [c.weight_mg for c in b.comparables]
    assert ws == sorted(ws, key=lambda w: (abs(w - 100000), w))


def test_empirical_quantiles_from_twenty_jobs():
    losses = list(range(200, 400, 10))  # 20 jobs: 200..390
    assert len(losses) == EMPIRICAL_MIN_N
    h = [hist(i, x, k=f"K{i}") for i, x in enumerate(losses)]
    b = benchmark_loss("necklace", 100000, 360, h, PRIOR, technique="handmade", purity_ppt=916)
    assert b.method == "EMPIRICAL"
    assert (b.expected_low_bp, b.expected_high_bp, b.upper_bp) == (240, 340, 380)  # nearest rank p25, p75, p95
    assert b.band == "BORDERLINE"
    assert "20 signed jobs" in " ".join(b.reasons)


def test_no_prior_row_is_an_error_not_a_guess():
    with pytest.raises(LookupError):
        benchmark_loss("anklet", 50000, 300, [], PRIOR, technique="handmade", purity_ppt=916)


def test_rejects_non_integer_inputs():
    with pytest.raises(TypeError):
        benchmark_loss("necklace", 100000, 3.3, [], PRIOR, technique="handmade", purity_ppt=916)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        benchmark_loss("necklace", 100000.0, 330, [], PRIOR, technique="handmade", purity_ppt=916)  # type: ignore[arg-type]


# ------------------------------------------------------------------ pattern (CUSUM)


def test_single_high_loss_is_not_a_pattern():
    h = [hist(1, 250), hist(2, 240), hist(3, 260)]
    b = benchmark_loss("necklace", 100000, 420, h, PRIOR, technique="handmade", purity_ppt=916, karigar_id="K1",
                       jeweller_id="J1", closed_at="2026-03-01T10:00:00Z")
    assert b.pattern_flag is False
    assert b.band == "NEEDS_REVIEW"  # the number is above the upper limit, but no pattern is claimed
    assert not any("rose" in r or "pattern" in r for r in b.reasons)


def test_rising_losses_on_one_account_raise_the_pattern_flag():
    # z vs prior (250, 60): 0.2, 0.8, 1.3 -> then the current 1.9
    h = [hist(i, x, day=i) for i, x in enumerate([262, 298, 328], start=1)]
    b = benchmark_loss("necklace", 100000, 364, h, PRIOR, technique="handmade", purity_ppt=916, karigar_id="K1",
                       jeweller_id="J1", closed_at="2026-02-01T10:00:00Z")
    assert b.pattern_flag is True and b.band == "NEEDS_REVIEW"
    text = " ".join(b.reasons)
    assert "(2.98%, 3.28%, 3.64%)" in text  # the first job (z 0.2) is inside the CUSUM allowance


def test_pattern_needs_three_jobs_and_same_account():
    two = [hist(1, 340, day=1)]
    b = benchmark_loss("necklace", 100000, 400, two, PRIOR, technique="handmade", purity_ppt=916, karigar_id="K1",
                       jeweller_id="J1", closed_at="2026-02-01T10:00:00Z")
    assert b.pattern_flag is False  # only two jobs
    other = [hist(i, x, day=i, j="J2") for i, x in enumerate([262, 298, 328], start=1)]
    b = benchmark_loss("necklace", 100000, 364, other, PRIOR, technique="handmade", purity_ppt=916, karigar_id="K1",
                       jeweller_id="J1", closed_at="2026-02-01T10:00:00Z")
    assert b.pattern_flag is False  # the rising jobs belong to another account


def test_falling_back_breaks_the_pattern():
    h = [hist(i, x, day=i) for i, x in enumerate([262, 298, 328, 364], start=1)]
    b = benchmark_loss("necklace", 100000, 200, h, PRIOR, technique="handmade", purity_ppt=916, karigar_id="K1",
                       jeweller_id="J1", closed_at="2026-02-01T10:00:00Z")
    assert b.pattern_flag is False and b.band == "NORMAL"


def test_seed_drift_pair_is_the_only_flagged_account():
    seed = json.loads((REPO / "seed" / "out" / "seed.json").read_text(encoding="utf-8"))
    closed = [j for j in seed["jobs"] if j["status"] in ("CLOSED", "DISPUTED") and j["_generator"]["target_loss_bp"]]
    names = {p["id"]: p["name"] for p in seed["parties"]}
    history = [HistoryJob(job_id=j["id"], karigar_id=j["karigar_id"], jeweller_id=j["jeweller_id"],
                          design_category=j["design_category"], technique=j["technique"], weight_mg=j["issue"]["gross_mg"],
                          purity_ppt=j["issue"]["purity_ppt"], loss_bp=j["_generator"]["target_loss_bp"],
                          closed_at=j["return"]["returned_at"]) for j in closed]
    flagged = set()
    for h in history:  # judge each job against the jobs closed before it
        earlier = [x for x in history if x.closed_at < h.closed_at]
        b = benchmark_loss(h.design_category, h.weight_mg, h.loss_bp, earlier, PRIOR, technique=h.technique,
                           purity_ppt=h.purity_ppt, karigar_id=h.karigar_id, jeweller_id=h.jeweller_id, closed_at=h.closed_at)
        if b.pattern_flag:
            flagged.add((names[h.karigar_id], names[h.jeweller_id]))
    assert flagged == {("Bikash Das", "Kaveri Ornaments")}


# ------------------------------------------------------------------ properties


losses = st.integers(min_value=0, max_value=2000)


@settings(max_examples=200, deadline=None)
@given(st.lists(losses, max_size=40), losses)
def test_band_is_monotone_in_loss_without_pattern(hist_losses, loss):
    h = [hist(i, x, k=f"K{i}") for i, x in enumerate(hist_losses)]  # different accounts: no pattern
    order = {"NORMAL": 0, "BORDERLINE": 1, "NEEDS_REVIEW": 2}
    a = benchmark_loss("necklace", 100000, loss, h, PRIOR, technique="handmade", purity_ppt=916)
    b = benchmark_loss("necklace", 100000, loss + 25, h, PRIOR, technique="handmade", purity_ppt=916)
    assert order[a.band] <= order[b.band]
    assert a.expected_low_bp <= a.expected_high_bp <= a.upper_bp
    assert all(type(x) is int for x in (a.expected_low_bp, a.expected_high_bp, a.upper_bp, a.actual_loss_bp))


@settings(max_examples=200, deadline=None)
@given(st.lists(losses, max_size=30), losses, st.integers(min_value=0, max_value=300))
def test_reasons_are_plain_and_point_at_a_number(hist_losses, loss, pending):
    h = [hist(i, x, day=i) for i, x in enumerate(hist_losses)]
    b = benchmark_loss("necklace", 100000, loss + pending, h, PRIOR, technique="handmade", purity_ppt=916,
                       pending_recoverable_bp=pending, karigar_id="K1", jeweller_id="J1", closed_at="2027-01-01T10:00:00Z")
    assert b.reasons
    for r in b.reasons:
        assert r.endswith(".") and any(ch.isdigit() for ch in r), r
        assert not any(w in r.lower() for w in BLAME), r
