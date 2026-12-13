"""Small exact helpers for analytics. These are statistics and display helpers, not gold arithmetic:
fine gold and loss basis points are computed only by packages/finegold (person A) and passed in."""
from __future__ import annotations

from fractions import Fraction
from math import isqrt


def round_half_even(x: Fraction | int) -> int:
    """Nearest integer, ties to even (matches the contract's rounding)."""
    return round(Fraction(x))  # Fraction.__round__ rounds half to even


def sqrt_fraction(x: Fraction) -> Fraction:
    """Square root to 1/100, exact and deterministic (no floats)."""
    if x < 0:
        raise ValueError("negative variance")
    return Fraction(isqrt(int(x * 10000)), 100)


def pct_of_bp(bp: int) -> str:
    """330 -> '3.30%'."""
    sign = "-" if bp < 0 else ""
    bp = abs(bp)
    return f"{sign}{bp // 100}.{bp % 100:02d}%"


def share_pct(num: int, den: int) -> int:
    """Whole-number percentage, ties to even. den must be positive."""
    if den <= 0:
        raise ValueError("denominator must be positive")
    return round_half_even(Fraction(100 * num, den))


def median(values: list[int]) -> Fraction:
    if not values:
        raise ValueError("median of nothing")
    s = sorted(values)
    n = len(s)
    return Fraction(s[n // 2]) if n % 2 else Fraction(s[n // 2 - 1] + s[n // 2], 2)


def fmt_fraction(x: Fraction) -> str:
    """1 -> '1', 3/2 -> '1.5', 7/3 -> '2.3' (one decimal, ties to even)."""
    tenths = round_half_even(x * 10)
    return str(tenths // 10) if tenths % 10 == 0 else f"{tenths // 10}.{tenths % 10}"
