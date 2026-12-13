"""Panch: is this loss normal for this kind of work? (design doc 5.7, plan Task 2)

Pure function. The caller (router, with A's repository) passes the job's loss and pending recoverable
gold in basis points, both computed by packages/finegold over the same issued fine weight, plus the
signed history and the shop prior. Nothing here computes fine gold.

Method
- Comparables: signed jobs that fall in the same shop-prior cell (design type, technique, weight band,
  karat) as this job. Up to 5, nearest in weight, are returned as evidence.
- Fewer than 20 comparables: shrink toward the prior with k = 5,
  mean = (n * observed_mean + k * prior_mean) / (n + k), spread blended the same way.
  Usual range = mean -/+ sd. NORMAL up to mean + sd, BORDERLINE up to mean + 1.645 sd (about the 95th).
- 20 or more: empirical nearest-rank quantiles. Usual range = p25..p75. NORMAL up to p75,
  BORDERLINE up to p95.
- Above that: NEEDS_REVIEW. Also NEEDS_REVIEW when a one-sided CUSUM over the same karigar and
  jeweller's jobs (each scored against its own prior row) has risen for at least 3 consecutive jobs
  and reached 2 sd. A single high loss never sets the pattern flag.
- Thresholds are rounded to whole basis points first, so the band always agrees with the
  percentages shown in the reasons.
- Reasons are plain sentences about numbers. They never name or describe a person.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import ceil
from typing import Any, Sequence

from ._num import pct_of_bp, round_half_even, sqrt_fraction
from .prior import KARAT_BY_PPT, PriorRow, PriorTable

K_SHRINK = 5
EMPIRICAL_MIN_N = 20
Z95 = Fraction(1645, 1000)
CUSUM_K = Fraction(1, 2)  # allowance, in sd
CUSUM_H = Fraction(2)  # decision level, in sd
CUSUM_MIN_RUN = 3
MAX_COMPARABLES = 5

NORMAL, BORDERLINE, NEEDS_REVIEW = "NORMAL", "BORDERLINE", "NEEDS_REVIEW"
PLURAL = {"necklace": "necklaces", "chain": "chains", "bangle": "bangles", "ring": "rings", "earrings": "earrings",
          "pendant": "pendants"}


@dataclass(frozen=True)
class HistoryJob:
    """One closed, dual-signed job. loss_bp and pending_recoverable_bp come from packages/finegold."""
    job_id: str
    karigar_id: str
    jeweller_id: str
    design_category: str
    technique: str
    weight_mg: int
    purity_ppt: int
    loss_bp: int
    pending_recoverable_bp: int = 0
    closed_at: str = ""  # ISO 8601 UTC; orders the pattern check

    @property
    def net_loss_bp(self) -> int:
        return self.loss_bp - self.pending_recoverable_bp


@dataclass(frozen=True)
class Comparable:
    job_id: str
    loss_bp: int  # after pending recovery
    weight_mg: int


@dataclass(frozen=True)
class Benchmark:
    band: str
    expected_low_bp: int
    expected_high_bp: int
    actual_loss_bp: int  # judged loss, after pending recovery
    comparables: tuple[Comparable, ...]
    reasons: tuple[str, ...]
    pattern_flag: bool
    upper_bp: int  # BORDERLINE up to here
    n_signed: int
    method: str  # PRIOR, BLENDED or EMPIRICAL

    def to_dict(self, job_id: str) -> dict[str, Any]:
        """GET /analytics/benchmark response (BenchmarkResult in contracts/openapi.yaml)."""
        return {
            "job_id": job_id, "band": self.band, "expected_low_bp": self.expected_low_bp,
            "expected_high_bp": self.expected_high_bp, "actual_loss_bp": self.actual_loss_bp,
            "comparables": [{"job_id": c.job_id, "loss_bp": c.loss_bp, "weight_mg": c.weight_mg} for c in self.comparables],
            "reasons": list(self.reasons), "pattern_flag": self.pattern_flag,
        }


def _int(name: str, v: Any) -> int:
    if type(v) is not int:
        raise TypeError(f"{name} must be an integer, got {type(v).__name__}")
    return v


def _quantile(sorted_vals: list[int], p: Fraction) -> int:
    """Nearest rank: the smallest value with at least p of the data at or below it."""
    return sorted_vals[max(1, ceil(p * len(sorted_vals))) - 1]


def _sample_sd(vals: list[int]) -> Fraction:
    n = len(vals)
    mean = Fraction(sum(vals), n)
    return sqrt_fraction(sum((Fraction(v) - mean) ** 2 for v in vals) / (n - 1))


def _cell_label(row: PriorRow, category: str, technique: str, purity_ppt: int) -> str:
    what = f"{technique} {PLURAL.get(category, category)}"
    if row.weight_band != "*":
        lo, _, hi = row.weight_band.rstrip("g").partition("-")
        what += f" of {lo}–{hi} g" if hi else f" of {lo.rstrip('+')} g or more"
    if row.karat != "*":
        what += f" in {row.karat}"
    elif purity_ppt in KARAT_BY_PPT:
        what += f" in {KARAT_BY_PPT[purity_ppt]}"
    return what


def _pattern(prior: PriorTable, history: Sequence[HistoryJob], current: HistoryJob | None) -> list[HistoryJob] | None:
    """Trailing run of the same account's jobs over which the CUSUM rose, if it signals drift."""
    if current is None:
        return None
    jobs = sorted((h for h in history if h.karigar_id == current.karigar_id and h.jeweller_id == current.jeweller_id
                   and h.job_id != current.job_id), key=lambda h: (h.closed_at, h.job_id))
    jobs.append(current)
    s, prev, run = Fraction(0), Fraction(0), []
    for h in jobs:
        row = prior.lookup(h.design_category, h.technique, h.weight_mg, h.purity_ppt)
        if row is None:
            continue
        z = Fraction(h.net_loss_bp - row.mean_bp, row.sd_bp)
        s = max(Fraction(0), s + z - CUSUM_K)
        run = run + [h] if s > prev else []
        prev = s
    return run if len(run) >= CUSUM_MIN_RUN and s >= CUSUM_H else None


def benchmark_loss(category: str, weight_mg: int, loss_bp: int, history: Sequence[HistoryJob], prior: PriorTable, *,
                   technique: str, purity_ppt: int, pending_recoverable_bp: int = 0, karigar_id: str | None = None,
                   jeweller_id: str | None = None, job_id: str = "current", closed_at: str = "9999") -> Benchmark:
    weight_mg, loss_bp = _int("weight_mg", weight_mg), _int("loss_bp", loss_bp)
    purity_ppt, pending_recoverable_bp = _int("purity_ppt", purity_ppt), _int("pending_recoverable_bp", pending_recoverable_bp)
    row = prior.lookup(category, technique, weight_mg, purity_ppt)
    if row is None:
        raise LookupError(f"no shop-prior row for {technique} {category}; add one to the signed table first")
    judged = loss_bp - pending_recoverable_bp

    same = [h for h in history if h.job_id != job_id and
            prior.lookup(h.design_category, h.technique, h.weight_mg, h.purity_ppt) == row]
    n = len(same)
    vals = sorted(h.net_loss_bp for h in same)

    if n >= EMPIRICAL_MIN_N:
        method = "EMPIRICAL"
        low, high = _quantile(vals, Fraction(25, 100)), _quantile(vals, Fraction(75, 100))
        upper = _quantile(vals, Fraction(95, 100))
    else:
        method = "PRIOR" if n == 0 else "BLENDED"
        obs_mean = Fraction(sum(vals), n) if n else Fraction(0)
        obs_sd = _sample_sd(vals) if n >= 2 else Fraction(row.sd_bp)
        mean = (n * obs_mean + K_SHRINK * row.mean_bp) / (n + K_SHRINK)
        sd = (n * obs_sd + K_SHRINK * row.sd_bp) / (n + K_SHRINK)
        low, high, upper = round_half_even(mean - sd), round_half_even(mean + sd), round_half_even(mean + Z95 * sd)
    upper = max(upper, high)

    current = HistoryJob(job_id, karigar_id, jeweller_id, category, technique, weight_mg, purity_ppt, loss_bp,
                         pending_recoverable_bp, closed_at) if karigar_id and jeweller_id else None
    run = _pattern(prior, history, current)

    if run:
        band = NEEDS_REVIEW
    elif judged <= high:
        band = NORMAL
    elif judged <= upper:
        band = BORDERLINE
    else:
        band = NEEDS_REVIEW

    where = "below" if judged < low else "within" if judged <= high else "above"
    reasons = [f"Loss of {pct_of_bp(judged)} is {where} the usual range of {pct_of_bp(low)} to {pct_of_bp(high)} "
               f"for {_cell_label(row, category, technique, purity_ppt)}."]
    prior_txt = f"{pct_of_bp(row.mean_bp)} ± {pct_of_bp(row.sd_bp)}"
    if method == "PRIOR":
        reasons.append(f"The usual range is the shop prior both sides signed ({prior_txt}); there are no signed jobs of this kind yet.")
    elif method == "BLENDED":
        reasons.append(f"The usual range blends the shop prior ({prior_txt}) with {n} signed job{'s' if n != 1 else ''} of this kind.")
    else:
        reasons.append(f"The usual range comes from {n} signed jobs of this kind.")

    if band == NORMAL:
        reasons.append(f"It is at or below {pct_of_bp(high)}, so it is Normal.")
    elif band == BORDERLINE:
        reasons.append(f"It is within the upper limit of {pct_of_bp(upper)}, so it is Borderline, not Needs review.")
    elif not run:
        reasons.append(f"It is above the upper limit of {pct_of_bp(upper)}, so the number needs review: re-weigh together, "
                       f"weigh any leftover metal, or send the scrap for assay.")

    if pending_recoverable_bp:
        reasons.append(f"{pct_of_bp(pending_recoverable_bp)} expected back from the refiner was subtracted first "
                       f"({pct_of_bp(loss_bp)} before that).")
    elif band != NORMAL:
        reasons.append(f"No pending recoverable gold was booked (0.00%); sending dust to the refiner may recover part of it.")

    if run:
        losses = ", ".join(pct_of_bp(h.net_loss_bp) for h in run)
        reasons.append(f"The last {len(run)} jobs on this account were each further above their usual level ({losses}), "
                       "so it is marked Needs review.")

    comps = sorted(same, key=lambda h: (abs(h.weight_mg - weight_mg), h.weight_mg, h.job_id))[:MAX_COMPARABLES]
    return Benchmark(band=band, expected_low_bp=low, expected_high_bp=high, actual_loss_bp=judged,
                     comparables=tuple(Comparable(h.job_id, h.net_loss_bp, h.weight_mg) for h in comps),
                     reasons=tuple(reasons), pattern_flag=bool(run), upper_bp=upper, n_signed=n, method=method)
