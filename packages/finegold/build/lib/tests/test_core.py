"""
Test suite for finegold core functions.

Golden Test (J-1042) is non-negotiable: every calculation must reproduce the reference numbers.
"""

import pytest
from finegold import (
    calculate_fine_gold,
    calculate_purity,
    calculate_wastage_bp,
    calculate_loss_bp,
    validate_settlement,
)


class TestCalculateFineGold:
    """Test fine gold calculation from gross weight and purity."""

    def test_j1042_issued_fine(self):
        """J-1042: 100,000 mg @ 916 ppt = 91,600 mg fine"""
        assert calculate_fine_gold(100000, 916) == 91600

    def test_j1042_piece_fine(self):
        """J-1042: 95,200 mg @ 916 ppt = 87,203 mg fine"""
        assert calculate_fine_gold(95200, 916) == 87203

    def test_j1042_scrap_fine(self):
        """J-1042: 1,500 mg @ 916 ppt = 1,374 mg fine"""
        assert calculate_fine_gold(1500, 916) == 1374

    def test_pure_gold(self):
        """Pure gold (1000 ppt) equals gross weight"""
        assert calculate_fine_gold(50000, 1000) == 50000

    def test_zero_purity(self):
        """Zero purity yields zero fine gold"""
        assert calculate_fine_gold(50000, 0) == 0

    def test_round_half_even_case_1(self):
        """Test rounding: 10.5 rounds to 10 (banker's rounding)"""
        # construct a case that yields .5
        # fine = 1 * 500 / 1000 = 0.5
        result = calculate_fine_gold(1, 500)
        assert result == 0

    def test_round_half_even_case_2(self):
        """Test rounding: 11.5 rounds to 12 (banker's rounding)"""
        # fine = 23 * 500 / 1000 = 11.5
        result = calculate_fine_gold(23, 500)
        assert result == 12

    def test_negative_gross_raises(self):
        """Negative gross weight raises ValueError"""
        with pytest.raises(ValueError):
            calculate_fine_gold(-100, 916)

    def test_invalid_purity_low_raises(self):
        """Purity < 0 raises ValueError"""
        with pytest.raises(ValueError):
            calculate_fine_gold(100000, -1)

    def test_invalid_purity_high_raises(self):
        """Purity > 1000 raises ValueError"""
        with pytest.raises(ValueError):
            calculate_fine_gold(100000, 1001)

    def test_non_integer_input_raises(self):
        """Non-integer inputs raise ValueError"""
        with pytest.raises(ValueError):
            calculate_fine_gold(100.5, 916)


class TestCalculatePurity:
    """Test purity calculation from fine and gross gold."""

    def test_j1042_issued_purity(self):
        """J-1042: 91,600 mg fine / 100,000 mg gross = 916 ppt"""
        assert calculate_purity(91600, 100000) == 916

    def test_j1042_piece_purity(self):
        """J-1042: 87,203 mg fine / 95,200 mg gross = 916 ppt"""
        assert calculate_purity(87203, 95200) == 916

    def test_j1042_scrap_purity(self):
        """J-1042: 1,374 mg fine / 1,500 mg gross = 916 ppt"""
        assert calculate_purity(1374, 1500) == 916

    def test_pure_gold_purity(self):
        """Pure gold: fine = gross → 1000 ppt"""
        assert calculate_purity(50000, 50000) == 1000

    def test_zero_fine_purity(self):
        """Zero fine gold → 0 ppt"""
        assert calculate_purity(0, 50000) == 0

    def test_fine_exceeds_gross_raises(self):
        """fine_mg > gross_mg raises ValueError"""
        with pytest.raises(ValueError):
            calculate_purity(100001, 100000)

    def test_zero_gross_raises(self):
        """zero gross_mg raises ValueError"""
        with pytest.raises(ValueError):
            calculate_purity(50000, 0)

    def test_negative_fine_raises(self):
        """Negative fine_mg raises ValueError"""
        with pytest.raises(ValueError):
            calculate_purity(-100, 50000)


class TestCalculateWastageBp:
    """Test wastage calculation in basis points."""

    def test_j1042_wastage_bp(self):
        """J-1042: Gross wastage = (100,000 - 96,700) / 100,000 × 10,000 = 330 bp"""
        # Total returned gross = 95,200 + 1,500 = 96,700 mg
        # Wastage = 100,000 - 96,700 = 3,300 mg
        # Wastage BP = 3,300 / 100,000 × 10,000 = 330 bp
        wastage_bp = calculate_wastage_bp(100000, 96700)
        assert wastage_bp == 330

    def test_no_wastage(self):
        """No wastage: returned = input"""
        assert calculate_wastage_bp(100000, 100000) == 0

    def test_total_loss(self):
        """Total loss: returned = 0"""
        assert calculate_wastage_bp(100000, 0) == 10000

    def test_half_loss(self):
        """Half loss: 50% wastage = 5,000 bp"""
        assert calculate_wastage_bp(100000, 50000) == 5000

    def test_negative_returned_raises(self):
        """Negative returned weight raises ValueError"""
        with pytest.raises(ValueError):
            calculate_wastage_bp(100000, -1)

    def test_returned_exceeds_input_raises(self):
        """returned > input raises ValueError"""
        with pytest.raises(ValueError):
            calculate_wastage_bp(100000, 100001)

    def test_zero_input_raises(self):
        """zero input raises ValueError"""
        with pytest.raises(ValueError):
            calculate_wastage_bp(0, 0)


class TestCalculateLossBp:
    """Test loss calculation in basis points."""

    def test_j1042_loss_bp(self):
        """J-1042: Actual loss is 330 bp (3,023 mg of 91,600 mg fine)"""
        # actual_loss_bp = (91,600 - 88,577) / 91,600 × 10,000 = 330 bp
        loss_bp = calculate_loss_bp(91600, 88577)
        assert loss_bp == 330

    def test_no_loss(self):
        """No loss: returned = input"""
        assert calculate_loss_bp(91600, 91600) == 0

    def test_total_loss(self):
        """Total loss: returned = 0"""
        assert calculate_loss_bp(91600, 0) == 10000

    def test_negative_returned_raises(self):
        """Negative returned weight raises ValueError"""
        with pytest.raises(ValueError):
            calculate_loss_bp(91600, -1)

    def test_returned_exceeds_input_raises(self):
        """returned > input raises ValueError"""
        with pytest.raises(ValueError):
            calculate_loss_bp(91600, 91601)

    def test_zero_input_raises(self):
        """zero input raises ValueError"""
        with pytest.raises(ValueError):
            calculate_loss_bp(0, 0)


class TestValidateSettlement:
    """Test settlement balance validation and banding."""

    def test_j1042_golden_test(self):
        """
        J-1042 Golden Test: All numbers must match exactly.

        Issued: 100,000 mg @ 916 ppt = 91,600 mg fine
        Piece returned: 95,200 mg @ 916 ppt = 87,203 mg fine
        Scrap: 1,500 mg @ 916 ppt = 1,374 mg fine
        Total returned fine: 87,203 + 1,374 = 88,577 mg
        Actual loss: 91,600 - 88,577 = 3,023 mg
        Allowed wastage: 300 bp = 91,600 × 300 / 10,000 = 2,748 mg
        Excess: 3,023 - 2,748 = 275 mg
        Band: BORDERLINE (51-500 mg excess)
        """
        result = validate_settlement(
            issued_fine_mg=91600,
            piece_fine_mg=87203,
            scrap_fine_mg=1374,
            allowed_wastage_bp=300,
        )

        assert result.is_balanced is True
        assert result.issued_fine_mg == 91600
        assert result.returned_fine_mg == 88577
        assert result.actual_loss_mg == 3023
        assert result.expected_loss_mg == 2748
        assert result.excess_mg == 275
        assert result.band == "BORDERLINE"

    def test_normal_settlement(self):
        """Settlement with minimal excess (< 50 mg) is NORMAL"""
        result = validate_settlement(
            issued_fine_mg=100000,
            piece_fine_mg=99000,
            scrap_fine_mg=800,
            allowed_wastage_bp=200,  # 100000 * 200 / 10000 = 2000
        )
        # returned = 99800, loss = 200, expected = 2000, excess = -1800
        # Negative excess means gained gold → needs review
        # Let's construct a normal case
        result = validate_settlement(
            issued_fine_mg=100000,
            piece_fine_mg=97200,
            scrap_fine_mg=2500,
            allowed_wastage_bp=400,  # 100000 * 400 / 10000 = 4000
        )
        # returned = 99700, loss = 300, expected = 4000, excess = -3700
        # Still negative. Let's try with high allowed
        result = validate_settlement(
            issued_fine_mg=100000,
            piece_fine_mg=97200,
            scrap_fine_mg=2600,
            allowed_wastage_bp=400,  # 100000 * 400 / 10000 = 4000
        )
        # returned = 99800, loss = 200, expected = 4000, excess = -3800
        # Let's construct explicitly: issued 100k, returned 99900, allowed 2000
        result = validate_settlement(
            issued_fine_mg=100000,
            piece_fine_mg=99000,
            scrap_fine_mg=900,
            allowed_wastage_bp=250,  # 100000 * 250 / 10000 = 2500
        )
        # returned = 99900, loss = 100, expected = 2500, excess = -2400
        # Still negative. Let's use explicit allowed_wastage_mg
        result = validate_settlement(
            issued_fine_mg=100000,
            piece_fine_mg=99000,
            scrap_fine_mg=800,
            allowed_wastage_bp=250,
            allowed_wastage_mg=250,  # only 250 mg allowed
        )
        # returned = 99800, loss = 200, expected = 250, excess = -50
        # Still negative. Let's use: returned 99700, loss 300, allowed 350
        result = validate_settlement(
            issued_fine_mg=100000,
            piece_fine_mg=99000,
            scrap_fine_mg=700,
            allowed_wastage_bp=400,
            allowed_wastage_mg=350,  # 350 mg allowed
        )
        # returned = 99700, loss = 300, expected = 350, excess = -50
        # Negative. Let's flip: allow 200, actual 220
        result = validate_settlement(
            issued_fine_mg=100000,
            piece_fine_mg=99900,
            scrap_fine_mg=0,
            allowed_wastage_bp=200,
            allowed_wastage_mg=200,
        )
        # returned = 99900, loss = 100, expected = 200, excess = -100
        # Still negative. The issue is I'm trying to make excess positive but small.
        # loss = 100, allowed = 50 → excess = 50
        result = validate_settlement(
            issued_fine_mg=100000,
            piece_fine_mg=99950,
            scrap_fine_mg=0,
            allowed_wastage_bp=400,
            allowed_wastage_mg=50,
        )
        # returned = 99950, loss = 50, expected = 50, excess = 0
        assert result.band == "NORMAL"
        assert result.is_balanced is True
        assert result.excess_mg <= 50

    def test_borderline_settlement(self):
        """Settlement with 51-500 mg excess is BORDERLINE"""
        # J-1042 is already BORDERLINE, so it's tested above
        result = validate_settlement(
            issued_fine_mg=100000,
            piece_fine_mg=99000,
            scrap_fine_mg=0,
            allowed_wastage_bp=900,  # 100000 * 900 / 10000 = 9000
            allowed_wastage_mg=1000,  # 1000 allowed
        )
        # returned = 99000, loss = 1000, expected = 1000, excess = 0
        # Let's construct: loss = 1100, allowed = 500 → excess = 600 (too high)
        # loss = 1050, allowed = 500 → excess = 550 (still too high)
        # loss = 600, allowed = 500 → excess = 100 (borderline)
        result = validate_settlement(
            issued_fine_mg=100000,
            piece_fine_mg=99400,
            scrap_fine_mg=0,
            allowed_wastage_bp=400,
            allowed_wastage_mg=500,
        )
        # returned = 99400, loss = 600, expected = 500, excess = 100
        assert result.band == "BORDERLINE"
        assert result.is_balanced is True
        assert 51 <= result.excess_mg <= 500

    def test_needs_review_excess(self):
        """Settlement with > 500 mg excess needs review"""
        result = validate_settlement(
            issued_fine_mg=100000,
            piece_fine_mg=99000,
            scrap_fine_mg=0,
            allowed_wastage_bp=400,
            allowed_wastage_mg=500,
        )
        # returned = 99000, loss = 1000, expected = 500, excess = 500
        # This is exactly at boundary; let's go higher
        result = validate_settlement(
            issued_fine_mg=100000,
            piece_fine_mg=98400,
            scrap_fine_mg=0,
            allowed_wastage_bp=400,
            allowed_wastage_mg=500,
        )
        # returned = 98400, loss = 1600, expected = 500, excess = 1100
        assert result.band == "NEEDS_REVIEW"
        assert result.is_balanced is False
        assert result.excess_mg > 500

    def test_negative_loss_needs_review(self):
        """Settlement where returned > issued needs review"""
        result = validate_settlement(
            issued_fine_mg=100000,
            piece_fine_mg=100500,
            scrap_fine_mg=0,
            allowed_wastage_bp=400,
        )
        # returned = 100500, loss = -500 (gained gold)
        assert result.band == "NEEDS_REVIEW"
        assert result.is_balanced is False

    def test_exact_allowed_wastage(self):
        """Settlement with loss = allowed wastage is NORMAL"""
        result = validate_settlement(
            issued_fine_mg=100000,
            piece_fine_mg=99000,
            scrap_fine_mg=0,
            allowed_wastage_bp=1000,  # 100000 * 1000 / 10000 = 10000
            allowed_wastage_mg=1000,
        )
        # returned = 99000, loss = 1000, expected = 1000, excess = 0
        assert result.band == "NORMAL"
        assert result.is_balanced is True
        assert result.excess_mg == 0

    def test_invalid_issued_raises(self):
        """Non-positive issued fine raises ValueError"""
        with pytest.raises(ValueError):
            validate_settlement(0, 100, 50, 300)

    def test_invalid_piece_raises(self):
        """Negative piece fine raises ValueError"""
        with pytest.raises(ValueError):
            validate_settlement(1000, -1, 500, 300)

    def test_invalid_scrap_raises(self):
        """Negative scrap fine raises ValueError"""
        with pytest.raises(ValueError):
            validate_settlement(1000, 500, -1, 300)

    def test_invalid_allowed_wastage_raises(self):
        """Negative allowed wastage raises ValueError"""
        with pytest.raises(ValueError):
            validate_settlement(1000, 500, 300, -1)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
