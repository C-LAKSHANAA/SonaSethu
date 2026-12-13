"""
Rounding utilities for precise integer gold accounting.

Uses round-half-even (banker's rounding) to minimize systematic bias.
"""

from decimal import Decimal, ROUND_HALF_EVEN


def round_half_even(value: float | int | Decimal, decimals: int = 0) -> int:
    """
    Round a value using round-half-even (banker's rounding).

    Args:
        value: Numeric value to round
        decimals: Number of decimal places (default 0 for integers)

    Returns:
        Rounded integer

    Example:
        >>> round_half_even(100000 * 916 / 1000)
        91600
        >>> round_half_even(1374.5)
        1374
        >>> round_half_even(1375.5)
        1376
    """
    if decimals < 0:
        raise ValueError("decimals must be >= 0")

    d = Decimal(str(value))
    quantize_exp = Decimal(10) ** -decimals
    rounded = d.quantize(quantize_exp, rounding=ROUND_HALF_EVEN)
    return int(rounded)
