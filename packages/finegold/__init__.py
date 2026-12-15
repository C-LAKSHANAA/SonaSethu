"""
finegold: Pure Python integer gold accounting library.

All gold weights are in integer milligrams (_mg).
All purity values are in integer parts per thousand (_ppt).
All percentages are in integer basis points (_bp).
All money is in integer paise (_paise).

No LLM performs arithmetic; all results come from finegold functions.
"""

from .core import (
    calculate_fine_gold,
    calculate_purity,
    calculate_wastage_bp,
    calculate_loss_bp,
    validate_settlement,
    SettlementBalance,
)

from .rounding import round_half_even, div_round_half_even
from .settlement import Hisaab, compute_hisaab, labour_paise, metal_value_paise, net_weight_mg, within_tolerance, OPTIONS

__version__ = "1.0.0"
__all__ = [
    "calculate_fine_gold",
    "calculate_purity",
    "calculate_wastage_bp",
    "calculate_loss_bp",
    "validate_settlement",
    "SettlementBalance",
    "round_half_even",
    "div_round_half_even",
    "Hisaab",
    "compute_hisaab",
    "labour_paise",
    "metal_value_paise",
    "net_weight_mg",
    "within_tolerance",
    "OPTIONS",
]
