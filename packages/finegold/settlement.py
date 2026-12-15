"""
Hisaab: the money side of a job settlement, in integers only.

Definitions (agreed in the design document, section 2.4 "wastage is wages"):
  labour_paise           = labour_rate_paise_per_g x net weight of the finished piece (mg) / 1000
  wastage_margin_mg      = allowed_loss_mg - actual_loss_mg  (positive: the karigar saved metal)
  margin_value_paise     = wastage_margin_mg x gold_rate_paise_per_g / 1000
  effective_earnings     = labour + margin value (the margin is negative when he exceeded the allowance)
  deduction (DEDUCT_AT_RATE option) = excess_mg x gold_rate / 1000, taken from labour

No LLM ever computes these numbers: the ledger calls this module and agents only read the result.
"""

from dataclasses import dataclass, asdict
from typing import Optional

from .core import calculate_fine_gold, validate_settlement
from .rounding import div_round_half_even

OPTIONS = ("KARIGAR_RETURNS_METAL", "DEDUCT_AT_RATE", "HOLD_FOR_REFINER", "CARRY_FORWARD")


def _int(name: str, v: int, minimum: int = 0) -> int:
    if not isinstance(v, int) or isinstance(v, bool) or v < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {v!r}")
    return v


def net_weight_mg(gross_mg: int, stone_mg: int) -> int:
    """Metal weight: gross minus stones. Stones can never weigh more than the piece."""
    _int("gross_mg", gross_mg)
    _int("stone_mg", stone_mg)
    if stone_mg > gross_mg:
        raise ValueError("stone_mg cannot exceed gross_mg")
    return gross_mg - stone_mg


def labour_paise(labour_rate_paise_per_g: int, net_mg: int) -> int:
    return div_round_half_even(_int("labour_rate_paise_per_g", labour_rate_paise_per_g) * _int("net_mg", net_mg), 1000)


def metal_value_paise(fine_mg: int, gold_rate_paise_per_g: int) -> int:
    """Signed: a negative fine weight gives a negative value."""
    if not isinstance(fine_mg, int):
        raise ValueError("fine_mg must be an integer")
    return div_round_half_even(fine_mg * _int("gold_rate_paise_per_g", gold_rate_paise_per_g, 1), 1000)


@dataclass(frozen=True)
class Hisaab:
    issued_fine_mg: int
    piece_fine_mg: int
    scrap_fine_mg: int
    pending_recoverable_mg: int
    actual_loss_mg: int
    actual_loss_bp: int
    allowed_wastage_bp: int
    allowed_wastage_mg: int
    excess_mg: int  # never negative: how far over the allowance
    unrecovered_mg: int
    band: str
    labour_weight_mg: int
    labour_rate_paise_per_g: int
    labour_earned_paise: int
    wastage_margin_mg: int  # signed
    effective_earnings_paise: int  # signed
    gold_rate_paise_per_g: int
    deduction_paise: int  # value of the excess at the stated rate

    def as_dict(self) -> dict:
        return asdict(self)

    def options(self) -> list[dict]:
        """The four ways to settle an excess, with their amounts. Empty when there is no excess."""
        if self.excess_mg <= 0:
            return []
        return [
            {"option": "KARIGAR_RETURNS_METAL", "metal_mg": self.excess_mg},
            {"option": "DEDUCT_AT_RATE", "amount_paise": self.deduction_paise},
            {"option": "HOLD_FOR_REFINER"},
            {"option": "CARRY_FORWARD", "metal_mg": self.excess_mg},
        ]

    def payable_paise(self, option: Optional[str]) -> int:
        """Labour the jeweller pays now. Only DEDUCT_AT_RATE takes the excess out of labour."""
        if option is not None and option not in OPTIONS:
            raise ValueError(f"unknown option {option}")
        if option == "DEDUCT_AT_RATE" and self.excess_mg > 0:
            return max(0, self.labour_earned_paise - self.deduction_paise)
        return self.labour_earned_paise

    def karigar_owes_metal_mg(self, option: Optional[str]) -> int:
        """Fine gold the karigar still owes this jeweller after the settlement is signed."""
        if self.excess_mg <= 0 or option == "DEDUCT_AT_RATE":
            return 0
        return self.excess_mg


def compute_hisaab(
    *,
    issued_gross_mg: int,
    issued_stone_mg: int,
    issued_purity_ppt: int,
    piece_gross_mg: int,
    piece_stone_mg: int,
    piece_purity_ppt: int,
    scrap_gross_mg: int,
    scrap_purity_ppt: int,
    allowed_wastage_bp: int,
    labour_rate_paise_per_g: int,
    gold_rate_paise_per_g: int,
    pending_recoverable_mg: int = 0,
) -> Hisaab:
    """
    Full mass balance and pay for one job.

    Golden test J-1042: 100 g of 22K issued, 95.200 g piece and 1.500 g scrap returned (both 22K),
    3% allowance, labour Rs 450/g, gold Rs 13,250/g fine:
      issued 91,600 mg fine, piece 87,203, scrap 1,374, loss 3,023 (330 bp), allowed 2,748,
      excess 275, labour Rs 42,840.00, margin -275 mg, effective Rs 39,196.25, deduction Rs 3,643.75.
    """
    issued_fine = calculate_fine_gold(net_weight_mg(issued_gross_mg, issued_stone_mg), issued_purity_ppt)
    piece_net = net_weight_mg(piece_gross_mg, piece_stone_mg)
    piece_fine = calculate_fine_gold(piece_net, piece_purity_ppt)
    scrap_fine = calculate_fine_gold(_int("scrap_gross_mg", scrap_gross_mg), scrap_purity_ppt)
    _int("pending_recoverable_mg", pending_recoverable_mg)

    bal = validate_settlement(issued_fine, piece_fine, scrap_fine, _int("allowed_wastage_bp", allowed_wastage_bp))
    actual_loss = bal.actual_loss_mg
    loss_bp = div_round_half_even(actual_loss * 10000, issued_fine)
    excess = max(0, bal.excess_mg)
    margin = bal.expected_loss_mg - actual_loss
    labour = labour_paise(labour_rate_paise_per_g, piece_net)
    effective = labour + metal_value_paise(margin, gold_rate_paise_per_g)
    return Hisaab(
        issued_fine_mg=issued_fine,
        piece_fine_mg=piece_fine,
        scrap_fine_mg=scrap_fine,
        pending_recoverable_mg=pending_recoverable_mg,
        actual_loss_mg=actual_loss,
        actual_loss_bp=loss_bp,
        allowed_wastage_bp=allowed_wastage_bp,
        allowed_wastage_mg=bal.expected_loss_mg,
        excess_mg=excess,
        unrecovered_mg=max(0, actual_loss - pending_recoverable_mg),
        band=bal.band,
        labour_weight_mg=piece_net,
        labour_rate_paise_per_g=labour_rate_paise_per_g,
        labour_earned_paise=labour,
        wastage_margin_mg=margin,
        effective_earnings_paise=effective,
        gold_rate_paise_per_g=gold_rate_paise_per_g,
        deduction_paise=metal_value_paise(excess, gold_rate_paise_per_g),
    )


def within_tolerance(a_mg: int, b_mg: int, resolution_mg: int) -> bool:
    """Do-Kaanta: two readings agree when they differ by at most twice the scale's resolution."""
    return abs(_int("a_mg", a_mg) - _int("b_mg", b_mg)) <= 2 * _int("resolution_mg", resolution_mg, 1)
