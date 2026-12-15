"""
Core gold accounting functions.

All functions work exclusively with integers to prevent floating-point errors.
No approximations; all numbers are exact or use round-half-even rounding.
"""

from dataclasses import dataclass
from typing import Optional
from .rounding import div_round_half_even


@dataclass
class SettlementBalance:
    """Result of settlement balance validation."""

    is_balanced: bool
    issued_fine_mg: int
    returned_fine_mg: int
    actual_loss_mg: int
    expected_loss_mg: int
    excess_mg: int
    band: str  # NORMAL, BORDERLINE, NEEDS_REVIEW
    message: str


def calculate_fine_gold(gross_mg: int, purity_ppt: int) -> int:
    """
    Calculate fine gold weight from gross weight and purity.

    Formula: fine_mg = round_half_even(gross_mg × purity_ppt ÷ 1000)

    Args:
        gross_mg: Gross weight in integer milligrams
        purity_ppt: Purity in integer parts per thousand (916 = 22K)

    Returns:
        Fine gold weight in integer milligrams

    Raises:
        ValueError: If inputs are invalid

    Example:
        >>> calculate_fine_gold(100000, 916)
        91600
        >>> calculate_fine_gold(95200, 916)
        87203
        >>> calculate_fine_gold(1500, 916)
        1374
    """
    if not isinstance(gross_mg, int) or gross_mg < 0:
        raise ValueError(f"gross_mg must be non-negative integer, got {gross_mg}")
    if not isinstance(purity_ppt, int) or not (0 <= purity_ppt <= 1000):
        raise ValueError(f"purity_ppt must be integer 0-1000, got {purity_ppt}")

    # Calculate fine gold using precise integer arithmetic
    fine_mg = div_round_half_even(gross_mg * purity_ppt, 1000)
    return fine_mg


def calculate_purity(fine_mg: int, gross_mg: int) -> int:
    """
    Calculate purity from fine and gross gold weights.

    Formula: purity_ppt = round_half_even(fine_mg × 1000 ÷ gross_mg)

    Args:
        fine_mg: Fine gold weight in integer milligrams
        gross_mg: Gross weight in integer milligrams

    Returns:
        Purity in integer parts per thousand

    Raises:
        ValueError: If inputs are invalid or gross_mg is zero

    Example:
        >>> calculate_purity(91600, 100000)
        916
        >>> calculate_purity(87203, 95200)
        916
    """
    if not isinstance(fine_mg, int) or fine_mg < 0:
        raise ValueError(f"fine_mg must be non-negative integer, got {fine_mg}")
    if not isinstance(gross_mg, int) or gross_mg <= 0:
        raise ValueError(f"gross_mg must be positive integer, got {gross_mg}")
    if fine_mg > gross_mg:
        raise ValueError(f"fine_mg ({fine_mg}) cannot exceed gross_mg ({gross_mg})")

    purity_ppt = div_round_half_even(fine_mg * 1000, gross_mg)
    if not (0 <= purity_ppt <= 1000):
        raise ValueError(f"calculated purity {purity_ppt} out of valid range")
    return purity_ppt


def calculate_wastage_bp(gross_input_mg: int, gross_returned_mg: int) -> int:
    """
    Calculate wastage in basis points.

    Formula: wastage_bp = round_half_even((gross_input - gross_returned) × 10000 ÷ gross_input)

    Args:
        gross_input_mg: Original gross weight in integer milligrams
        gross_returned_mg: Returned gross weight in integer milligrams

    Returns:
        Wastage in integer basis points (0-10000, typically 0-500)

    Raises:
        ValueError: If inputs are invalid

    Example:
        >>> calculate_wastage_bp(100000, 97252)
        2748
        >>> calculate_wastage_bp(1500, 1500)
        0
    """
    if not isinstance(gross_input_mg, int) or gross_input_mg <= 0:
        raise ValueError(f"gross_input_mg must be positive integer, got {gross_input_mg}")
    if not isinstance(gross_returned_mg, int) or gross_returned_mg < 0:
        raise ValueError(f"gross_returned_mg must be non-negative integer, got {gross_returned_mg}")
    if gross_returned_mg > gross_input_mg:
        raise ValueError(
            f"gross_returned_mg ({gross_returned_mg}) cannot exceed "
            f"gross_input_mg ({gross_input_mg})"
        )

    wastage_bp = div_round_half_even((gross_input_mg - gross_returned_mg) * 10000, gross_input_mg)
    return wastage_bp


def calculate_loss_bp(fine_input_mg: int, fine_returned_mg: int) -> int:
    """
    Calculate loss in basis points.

    Formula: loss_bp = round_half_even((fine_input - fine_returned) × 10000 ÷ fine_input)

    Args:
        fine_input_mg: Original fine gold weight in integer milligrams
        fine_returned_mg: Returned fine gold weight in integer milligrams

    Returns:
        Loss in integer basis points

    Raises:
        ValueError: If inputs are invalid

    Example:
        >>> calculate_loss_bp(91600, 88577)
        330
        >>> calculate_loss_bp(91600, 91600)
        0
    """
    if not isinstance(fine_input_mg, int) or fine_input_mg <= 0:
        raise ValueError(f"fine_input_mg must be positive integer, got {fine_input_mg}")
    if not isinstance(fine_returned_mg, int) or fine_returned_mg < 0:
        raise ValueError(f"fine_returned_mg must be non-negative integer, got {fine_returned_mg}")
    if fine_returned_mg > fine_input_mg:
        raise ValueError(
            f"fine_returned_mg ({fine_returned_mg}) cannot exceed "
            f"fine_input_mg ({fine_input_mg})"
        )

    loss_bp = div_round_half_even((fine_input_mg - fine_returned_mg) * 10000, fine_input_mg)
    return loss_bp


def validate_settlement(
    issued_fine_mg: int,
    piece_fine_mg: int,
    scrap_fine_mg: int,
    allowed_wastage_bp: int,
    allowed_wastage_mg: Optional[int] = None,
) -> SettlementBalance:
    """
    Validate that a settlement balances and determine its band (NORMAL, BORDERLINE, NEEDS_REVIEW).

    Args:
        issued_fine_mg: Fine gold issued (integer mg)
        piece_fine_mg: Fine gold in returned piece (integer mg)
        scrap_fine_mg: Fine gold in scrap (integer mg)
        allowed_wastage_bp: Allowed wastage in basis points (integer bp)
        allowed_wastage_mg: Optional: Allowed wastage in mg. If not provided, calculated as
                            round_half_even(issued_fine_mg × allowed_wastage_bp ÷ 10000)

    Returns:
        SettlementBalance with balance status and band

    Logic:
        returned_fine = piece_fine + scrap_fine
        actual_loss = issued_fine - returned_fine
        expected_loss = round_half_even(issued_fine × allowed_wastage_bp ÷ 10000)
        excess = actual_loss - expected_loss

        Band determination:
        - NORMAL: 0 <= excess <= 50 mg
        - BORDERLINE: 51 <= excess <= 500 mg (or negative excess within reasonable bounds)
        - NEEDS_REVIEW: excess > 500 mg or significant negative excess

    Example (J-1042 golden test):
        >>> result = validate_settlement(91600, 87203, 1374, 300)
        >>> result.is_balanced
        True
        >>> result.band
        'BORDERLINE'
        >>> result.excess_mg
        275
    """
    if not isinstance(issued_fine_mg, int) or issued_fine_mg <= 0:
        raise ValueError(f"issued_fine_mg must be positive integer, got {issued_fine_mg}")
    if not isinstance(piece_fine_mg, int) or piece_fine_mg < 0:
        raise ValueError(f"piece_fine_mg must be non-negative integer, got {piece_fine_mg}")
    if not isinstance(scrap_fine_mg, int) or scrap_fine_mg < 0:
        raise ValueError(f"scrap_fine_mg must be non-negative integer, got {scrap_fine_mg}")
    if not isinstance(allowed_wastage_bp, int) or allowed_wastage_bp < 0:
        raise ValueError(f"allowed_wastage_bp must be non-negative integer, got {allowed_wastage_bp}")

    # Calculate returned fine gold
    returned_fine_mg = piece_fine_mg + scrap_fine_mg

    # Calculate expected loss in mg
    if allowed_wastage_mg is None:
        allowed_wastage_mg = div_round_half_even(issued_fine_mg * allowed_wastage_bp, 10000)

    # Calculate actual loss
    actual_loss_mg = issued_fine_mg - returned_fine_mg

    # Calculate excess (positive = more loss than allowed)
    excess_mg = actual_loss_mg - allowed_wastage_mg

    # Determine band.
    # A loss BELOW the allowance means the karigar saved metal: that is normal (and is his margin).
    # Only an impossible result (more fine gold returned than issued) needs review.
    if actual_loss_mg < 0:
        band = "NEEDS_REVIEW"
        is_balanced = False
    elif excess_mg <= 50:
        # Within the allowance, or at most 50 mg over it
        band = "NORMAL"
        is_balanced = True
    elif excess_mg <= 500:
        # Borderline; needs human review but may be acceptable
        band = "BORDERLINE"
        is_balanced = True
    else:
        # Significantly over tolerance
        band = "NEEDS_REVIEW"
        is_balanced = False

    message = (
        f"Issued: {issued_fine_mg} mg, Returned: {returned_fine_mg} mg, "
        f"Loss: {actual_loss_mg} mg (allowed: {allowed_wastage_mg} mg), "
        f"Excess: {excess_mg} mg, Band: {band}"
    )

    return SettlementBalance(
        is_balanced=is_balanced,
        issued_fine_mg=issued_fine_mg,
        returned_fine_mg=returned_fine_mg,
        actual_loss_mg=actual_loss_mg,
        expected_loss_mg=allowed_wastage_mg,
        excess_mg=excess_mg,
        band=band,
        message=message,
    )
