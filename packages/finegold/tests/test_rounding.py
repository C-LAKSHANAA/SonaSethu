"""
Test suite for finegold rounding utilities.

Banker's rounding (round-half-even) is critical for fair, unbiased accounting.
"""

import pytest
from finegold.rounding import round_half_even


class TestRoundHalfEven:
    """Test round-half-even (banker's rounding) behavior."""

    def test_round_down(self):
        """Values like X.4 round down"""
        assert round_half_even(2.4) == 2
        assert round_half_even(10.49) == 10

    def test_round_up(self):
        """Values like X.6 round up"""
        assert round_half_even(2.6) == 3
        assert round_half_even(10.51) == 11

    def test_round_half_even_to_even(self):
        """X.5 rounds to nearest even (half-even)"""
        assert round_half_even(0.5) == 0  # 0 is even
        assert round_half_even(1.5) == 2  # 2 is even
        assert round_half_even(2.5) == 2  # 2 is even
        assert round_half_even(3.5) == 4  # 4 is even
        assert round_half_even(4.5) == 4  # 4 is even

    def test_negative_values(self):
        """Rounding works for negative values"""
        assert round_half_even(-2.4) == -2
        assert round_half_even(-2.5) == -2
        assert round_half_even(-2.6) == -3
        assert round_half_even(-3.5) == -4

    def test_zero(self):
        """Zero stays zero"""
        assert round_half_even(0) == 0
        assert round_half_even(0.0) == 0

    def test_integers(self):
        """Integers pass through unchanged"""
        assert round_half_even(42) == 42
        assert round_half_even(-17) == -17

    def test_decimal_input(self):
        """Decimal inputs work"""
        from decimal import Decimal
        assert round_half_even(Decimal("1.5")) == 2
        assert round_half_even(Decimal("2.5")) == 2

    def test_string_input(self):
        """String inputs work"""
        assert round_half_even("1.5") == 2
        assert round_half_even("2.5") == 2

    def test_decimals_parameter(self):
        """decimals parameter (default 0) is for future use"""
        # The main use case is decimals=0 (round to integer)
        # decimals > 0 would be for rounding to decimal places
        # For now, just test that it doesn't break
        assert round_half_even(1.234, decimals=0) == 1

    def test_large_numbers(self):
        """Large numbers work correctly"""
        assert round_half_even(1000000.5) == 1000000  # 1000000 is even
        assert round_half_even(1000001.5) == 1000002  # 1000002 is even

    def test_very_small_numbers(self):
        """Very small decimal numbers work"""
        assert round_half_even(0.0001) == 0
        assert round_half_even(0.0005) == 0
        assert round_half_even(0.0009) == 0

    def test_negative_decimals_raises(self):
        """Negative decimals parameter raises ValueError"""
        with pytest.raises(ValueError):
            round_half_even(10.5, decimals=-1)

    def test_j1042_calculations(self):
        """J-1042 calculations use proper rounding"""
        # 100000 * 916 / 1000 = 91600.0 (exact)
        assert round_half_even(100000 * 916 / 1000) == 91600

        # 95200 * 916 / 1000 = 87203.2 → rounds to 87203
        assert round_half_even(95200 * 916 / 1000) == 87203

        # 1500 * 916 / 1000 = 1374.0 (exact)
        assert round_half_even(1500 * 916 / 1000) == 1374

        # 100000 * 300 / 10000 = 3000.0 (exact)
        assert round_half_even(100000 * 300 / 10000) == 3000

        # 91600 - 88577 = 3023 (integer math)
        assert 91600 - 88577 == 3023

        # (3023 - 2748) = 275 (integer math)
        assert 3023 - 2748 == 275


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
