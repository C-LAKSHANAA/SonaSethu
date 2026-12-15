"""Golden and edge tests for finegold.settlement (Hisaab)."""

import pytest

from finegold import compute_hisaab, div_round_half_even, validate_settlement, within_tolerance

J1042 = dict(
    issued_gross_mg=100000, issued_stone_mg=0, issued_purity_ppt=916,
    piece_gross_mg=95200, piece_stone_mg=0, piece_purity_ppt=916,
    scrap_gross_mg=1500, scrap_purity_ppt=916,
    allowed_wastage_bp=300, labour_rate_paise_per_g=45000, gold_rate_paise_per_g=1325000,
)


def test_j1042_golden_numbers():
    h = compute_hisaab(**J1042)
    assert (h.issued_fine_mg, h.piece_fine_mg, h.scrap_fine_mg) == (91600, 87203, 1374)
    assert (h.actual_loss_mg, h.actual_loss_bp, h.allowed_wastage_mg, h.excess_mg) == (3023, 330, 2748, 275)
    assert h.band == "BORDERLINE"
    assert h.labour_earned_paise == 4284000  # Rs 450/g x 95.200 g
    assert h.wastage_margin_mg == -275
    assert h.effective_earnings_paise == 3919625  # Rs 39,196.25
    assert h.deduction_paise == 364375  # Rs 3,643.75
    assert h.payable_paise("DEDUCT_AT_RATE") == 3919625
    assert h.payable_paise("CARRY_FORWARD") == 4284000
    assert h.karigar_owes_metal_mg("CARRY_FORWARD") == 275
    assert h.karigar_owes_metal_mg("DEDUCT_AT_RATE") == 0
    assert [o["option"] for o in h.options()] == ["KARIGAR_RETURNS_METAL", "DEDUCT_AT_RATE", "HOLD_FOR_REFINER", "CARRY_FORWARD"]


def test_saving_metal_is_normal_and_is_his_margin():
    # Design doc 2.4: 2.200 g lost against 2.748 g allowed -> margin +0.548 g, NORMAL
    h = compute_hisaab(**{**J1042, "piece_gross_mg": 97600, "scrap_gross_mg": 0})
    assert h.actual_loss_mg < h.allowed_wastage_mg
    assert h.band == "NORMAL"
    assert h.excess_mg == 0 and h.options() == []
    assert h.wastage_margin_mg > 0
    assert h.effective_earnings_paise > h.labour_earned_paise


def test_returned_more_than_issued_needs_review():
    r = validate_settlement(100000, 100500, 0, 400)
    assert r.band == "NEEDS_REVIEW"


def test_stones_are_not_gold():
    h = compute_hisaab(**{**J1042, "piece_gross_mg": 97200, "piece_stone_mg": 2000})
    assert h.labour_weight_mg == 95200 and h.piece_fine_mg == 87203


def test_stone_heavier_than_piece_rejected():
    with pytest.raises(ValueError):
        compute_hisaab(**{**J1042, "piece_stone_mg": 200000})


def test_floats_rejected():
    with pytest.raises((ValueError, TypeError)):
        compute_hisaab(**{**J1042, "gold_rate_paise_per_g": 13250.5})


def test_exact_rounding_without_floats():
    assert div_round_half_even(5, 2) == 2 and div_round_half_even(7, 2) == 4
    big = 10**18 + 1
    assert div_round_half_even(big * 916, 1000) == (big * 916 + 500) // 1000  # no float precision loss


@pytest.mark.parametrize("a,b,res,ok", [(100000, 100002, 1, True), (100000, 100003, 1, False), (100000, 100020, 10, True), (100000, 99960, 10, False)])
def test_within_tolerance(a, b, res, ok):
    assert within_tolerance(a, b, res) is ok
