"""Muhurat capacity radar (design doc 5.6): how full is the karigar's coming week?

utilisation_pct is a whole number (ties to even) and the level is read from that same number, so the
screen never shows "70% Available". AVAILABLE below 70, BUSY 70 to 100, FULL above 100.
The karigar sees the percentage; a jeweller sees only the level (for_jeweller), never hours or other
jewellers' work.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from numbers import Real
from typing import Any

from ._num import round_half_even

BUSY_FROM, FULL_ABOVE = 70, 100


@dataclass(frozen=True)
class CapacitySignal:
    level: str  # AVAILABLE, BUSY, FULL
    utilisation_pct: int

    def to_dict(self) -> dict[str, Any]:
        """GET /analytics/capacity/{karigar_id} for the karigar himself."""
        return {"level": self.level, "utilisation_pct": self.utilisation_pct}

    def for_jeweller(self) -> dict[str, Any]:
        """What any jeweller may see: the coarse level only."""
        return {"level": self.level}


def capacity_signal(demand_hours_next_7d: Real, capacity_hours_per_week: Real) -> CapacitySignal:
    if isinstance(demand_hours_next_7d, bool) or isinstance(capacity_hours_per_week, bool):
        raise TypeError("hours must be numbers")
    if demand_hours_next_7d < 0:
        raise ValueError("demand cannot be negative")
    if not capacity_hours_per_week > 0:
        raise ValueError("capacity must be positive")
    pct = round_half_even(Fraction(demand_hours_next_7d) * 100 / Fraction(capacity_hours_per_week))
    level = "FULL" if pct > FULL_ABOVE else "BUSY" if pct >= BUSY_FROM else "AVAILABLE"
    return CapacitySignal(level=level, utilisation_pct=pct)
