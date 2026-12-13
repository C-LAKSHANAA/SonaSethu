"""capacity_signal: AVAILABLE below 70%, BUSY 70-100%, FULL above 100%."""
from __future__ import annotations

from fractions import Fraction

import pytest
from hypothesis import given
from hypothesis import strategies as st

from .. import capacity_signal


@pytest.mark.parametrize("demand,cap,level,pct", [
    (0, 48, "AVAILABLE", 0), (33, 48, "AVAILABLE", 69), (34, 48, "BUSY", 71), (48, 48, "BUSY", 100),
    (49, 48, "FULL", 102), (59, 48, "FULL", 123), (35, 50, "BUSY", 70), (50.2, 50, "BUSY", 100), (50.3, 50, "FULL", 101),
])
def test_levels(demand, cap, level, pct):
    s = capacity_signal(demand, cap)
    assert (s.level, s.utilisation_pct) == (level, pct)


def test_seed_manjunath_coming_week_is_full():
    # seed: Manjunath K. has 59 h due next week against 48 h (see seed/tests)
    assert capacity_signal(59, 48).level == "FULL"


def test_jeweller_sees_only_the_level():
    s = capacity_signal(59, 48)
    assert s.for_jeweller() == {"level": "FULL"}
    assert s.to_dict() == {"level": "FULL", "utilisation_pct": 123}


def test_bad_inputs():
    with pytest.raises(ValueError):
        capacity_signal(10, 0)
    with pytest.raises(ValueError):
        capacity_signal(-1, 40)
    with pytest.raises(TypeError):
        capacity_signal(True, 40)


@given(st.integers(0, 500), st.integers(1, 120))
def test_level_agrees_with_the_shown_percentage(demand, cap):
    s = capacity_signal(demand, cap)
    assert type(s.utilisation_pct) is int
    assert abs(Fraction(s.utilisation_pct) - Fraction(100 * demand, cap)) <= Fraction(1, 2)
    expected = "FULL" if s.utilisation_pct > 100 else "BUSY" if s.utilisation_pct >= 70 else "AVAILABLE"
    assert s.level == expected
