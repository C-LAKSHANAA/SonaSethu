"""Sona Patra: the mutual trust profile (design doc 5.9, plan Task 2).

Only dual-signed facts count; anything signed by one side only is left out and the reasons say how
many. The profile is mutual: a karigar is described by jobs completed, on-time delivery, jobs within
the agreed loss, disputes and digital payments; a jeweller by days to payment, settlement speed,
dispute rate and whether agreed wastage was honoured. Every component carries plain reasons with
the numbers behind it. There is no single score.

Events (the router builds them from A's repository; `data` keys per event_type):
  JOB_CLOSED  design_category, due_date, delivered_on (ISO dates), within_allowance (bool)
  DISPUTE     resolved (bool), outcome (short text, e.g. "settled by re-weighing together")
  PAYMENT     method ("UPI" or "CASH"), days_to_payment (int, delivery to payment)
  SETTLEMENT  same_day (bool), wastage_honoured (bool: the allowance applied equals the one agreed)
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Mapping, Sequence

from ._num import fmt_fraction, median, share_pct

KARIGAR, JEWELLER = "karigar", "jeweller_owner"
PLURAL = {"necklace": "necklaces", "chain": "chains", "bangle": "bangles", "ring": "rings", "earrings": "earrings",
          "pendant": "pendants"}


@dataclass(frozen=True)
class ProfileEvent:
    event_type: str
    job_id: str
    dual_signed: bool
    data: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Component:
    key: str
    value_text: str
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class Profile:
    role: str
    components: tuple[Component, ...]
    reasons: tuple[str, ...]

    def to_dict(self, party_id: str) -> dict[str, Any]:
        """GET /profiles/{party_id} response."""
        return {"party_id": party_id, "role": self.role, "reasons": list(self.reasons),
                "components": [{"key": c.key, "value_text": c.value_text, "reasons": list(c.reasons)} for c in self.components]}


def _of(events: Sequence[ProfileEvent], kind: str) -> list[ProfileEvent]:
    return [e for e in events if e.event_type == kind]


def _jobs(n: int) -> str:
    return f"{n} job{'s' if n != 1 else ''}"


def _disputes(closed: int, disputes: list[ProfileEvent]) -> list[Component]:
    out = []
    if not disputes:
        out.append(Component("disputes", "None", (f"0 disputes in {_jobs(closed)}.",)))
    else:
        resolved = [d for d in disputes if d.data.get("resolved")]
        text = f"{len(disputes)} ({len(resolved)} settled)" if len(resolved) != len(disputes) else \
            f"{len(disputes)} (settled)" if len(disputes) == 1 else f"{len(disputes)} (all settled)"
        reasons = tuple(f"Dispute {i}: {d.data.get('outcome') or ('settled' if d.data.get('resolved') else 'still open')}."
                        for i, d in enumerate(disputes, start=1))
        out.append(Component("disputes", text, reasons))
    return out


def _karigar(events: Sequence[ProfileEvent]) -> list[Component]:
    closed = _of(events, "JOB_CLOSED")
    n = len(closed)
    if n == 0:
        return [Component("jobs_completed", "0 jobs", ("No jobs signed by both sides yet (0).",))]
    cats = Counter(e.data.get("design_category", "other") for e in closed)
    by_cat = ", ".join(f"{c} {PLURAL.get(k, k)}" for k, c in sorted(cats.items(), key=lambda x: (-x[1], x[0])))
    on_time = sum(1 for e in closed if date.fromisoformat(e.data["delivered_on"]) <= date.fromisoformat(e.data["due_date"]))
    within = sum(1 for e in closed if e.data.get("within_allowance"))
    upi = [e for e in _of(events, "PAYMENT") if e.data.get("method") == "UPI"]
    comps = [
        Component("jobs_completed", _jobs(n), (f"{_jobs(n)} signed by both sides: {by_cat}.",)),
        Component("on_time_rate", f"{share_pct(on_time, n)}%", (f"{on_time} of {n} delivered by the agreed due date.",)),
        Component("within_loss", f"{share_pct(within, n)}%", (f"{within} of {n} jobs within the agreed wastage allowance.",)),
    ]
    comps += _disputes(n, _of(events, "DISPUTE"))
    comps.append(Component("digital_payments", f"{len(upi)} UPI payment{'s' if len(upi) != 1 else ''}",
                           (f"{len(upi)} labour payment{'s' if len(upi) != 1 else ''} received by UPI through SonaSetu.",)))
    return comps


def _jeweller(events: Sequence[ProfileEvent]) -> list[Component]:
    closed = _of(events, "JOB_CLOSED")
    pays = [int(e.data["days_to_payment"]) for e in _of(events, "PAYMENT")]
    sett = _of(events, "SETTLEMENT")
    comps = []
    if pays:
        m = median(pays)
        comps.append(Component("days_to_payment", f"{fmt_fraction(m)} day{'s' if m != 1 else ''}",
                               (f"Median days from delivery to labour payment over {len(pays)} payment{'s' if len(pays) != 1 else ''}; "
                                f"slowest {max(pays)}.",)))
    else:
        comps.append(Component("days_to_payment", "No payments yet", ("0 labour payments signed by both sides yet.",)))
    if sett:
        same = sum(1 for e in sett if e.data.get("same_day"))
        honoured = sum(1 for e in sett if e.data.get("wastage_honoured"))
        comps.append(Component("settlement_speed", f"Same day: {share_pct(same, len(sett))}%",
                               (f"{same} of {len(sett)} settlements signed on the day of return.",)))
        comps.append(Component("wastage_honoured", f"{share_pct(honoured, len(sett))}%",
                               (f"Agreed wastage applied as signed in all {len(sett)} settlements." if honoured == len(sett) else
                                f"Agreed wastage applied as signed in {honoured} of {len(sett)} settlements.",)))
    else:
        comps.append(Component("settlement_speed", "No settlements yet", ("0 settlements signed by both sides yet.",)))
        comps.append(Component("wastage_honoured", "No settlements yet", ("0 settlements signed by both sides yet.",)))
    disputes = _of(events, "DISPUTE")
    if closed:
        comps.append(Component("dispute_rate", f"{share_pct(len(disputes), len(closed))}%",
                               (f"{len(disputes)} dispute{'s' if len(disputes) != 1 else ''} in {_jobs(len(closed))}.",)))
    return comps


def trust_profile(role: str, events: Sequence[ProfileEvent]) -> Profile:
    if role not in (KARIGAR, JEWELLER):
        raise ValueError(f"profiles exist for karigars and jewellers, not {role!r}")
    signed = [e for e in events if e.dual_signed]
    left_out = len(events) - len(signed)
    comps = _karigar(signed) if role == KARIGAR else _jeweller(signed)
    reasons = [f"Only facts signed by both sides are counted ({len(signed)} records)."]
    if left_out:
        reasons.append(f"{left_out} record{'s' if left_out != 1 else ''} signed by one side only "
                       f"{'were' if left_out != 1 else 'was'} left out.")
    return Profile(role=role, components=tuple(comps), reasons=tuple(reasons))
