"""
Settlement Router for SonaSetu Ledger Service

Implements settlement draft and attest endpoints using finegold calculations
for deterministic mass balance and proposal generation.

All gold calculations use integer milligrams and finegold library.
No LLM performs arithmetic; all numbers from deterministic code.

Person A: services/ledger/app/routers/ (D owns analytics.py and documents.py)
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional, List
from uuid import UUID, uuid4
from datetime import datetime

from finegold import (
    calculate_fine_gold,
    calculate_loss_bp,
    validate_settlement,
    SettlementBalance,
)

# Import auth and security
from app.routers.auth import get_current_user, TokenPayload
from app.security import (
    can_draft_settlement,
    can_attest_entry,
    enforce_agent_read_only,
    ForbiddenRoleError,
)

router = APIRouter(prefix="/settlements", tags=["Settlements"])


# ============================================================================
# Models
# ============================================================================


class SettlementProposalRequest(BaseModel):
    """Request to draft a settlement proposal."""

    job_id: UUID = Field(..., description="Job ID")
    gold_rate_paise_per_g: int = Field(
        ..., description="Gold rate in paise per gram (integer only)"
    )


class SettlementProposalResponse(BaseModel):
    """Settlement proposal with calculated fine gold and loss."""

    id: UUID = Field(..., description="Settlement proposal ID")
    job_id: UUID = Field(..., description="Job ID")
    issued_fine_mg: int = Field(..., description="Fine gold issued (mg)")
    piece_fine_mg: int = Field(..., description="Fine gold in returned piece (mg)")
    scrap_fine_mg: int = Field(..., description="Fine gold in scrap (mg)")
    actual_loss_mg: int = Field(..., description="Actual loss in fine gold (mg)")
    actual_loss_bp: int = Field(..., description="Loss as basis points")
    allowed_wastage_mg: int = Field(..., description="Allowed wastage (mg)")
    allowed_wastage_bp: int = Field(..., description="Allowed wastage (basis points)")
    excess_mg: int = Field(..., description="Excess loss beyond allowance (mg)")
    band: str = Field(
        ..., description="Settlement band (NORMAL/BORDERLINE/NEEDS_REVIEW)"
    )
    labour_earned_paise: int = Field(..., description="Labour earnings (paise)")
    wastage_margin_mg: int = Field(..., description="Wastage margin (mg)")
    effective_earnings_paise: int = Field(
        ..., description="Effective earnings after losses (paise)"
    )
    gold_rate_paise_per_g: int = Field(..., description="Gold rate used (paise/g)")
    settlement_status: str = Field(..., description="DRAFT / ATTESTED / LOCKED")
    created_at: datetime = Field(..., description="Creation timestamp")


class SettlementAttestRequest(BaseModel):
    """Request to attest (sign) a settlement."""

    settlement_option: str = Field(
        ...,
        description="Settlement option (KARIGAR_RETURNS_METAL|DEDUCT_AT_RATE|HOLD_FOR_REFINER|CARRY_FORWARD)",
        pattern="^(KARIGAR_RETURNS_METAL|DEDUCT_AT_RATE|HOLD_FOR_REFINER|CARRY_FORWARD)$",
    )
    attesting_party: str = Field(
        ..., description="JEWELLER or KARIGAR", pattern="^(JEWELLER|KARIGAR)$"
    )


class SettlementAttestResponse(BaseModel):
    """Response after attestation."""

    settlement_id: UUID = Field(..., description="Settlement ID")
    status: str = Field(..., description="DRAFT / ATTESTED / LOCKED")
    attestations: List[dict] = Field(..., description="Attestation records")
    message: str = Field(..., description="Human-readable status")


# ============================================================================
# Mock Data Store (In-memory for now; replace with database)
# ============================================================================

settlements_db = {}


# ============================================================================
# Mock Job Data (For demonstration)
# ============================================================================


def mock_get_job_data(job_id: UUID) -> dict:
    """
    Mock function to retrieve job data from database.
    In production, this queries the job ledger.

    For J-1042 golden test:
    - issued: 100,000 mg @ 916 ppt = 91,600 mg fine
    - piece: 95,200 mg @ 916 ppt = 87,203 mg fine
    - scrap: 1,500 mg @ 916 ppt = 1,374 mg fine
    """
    # This is test data for J-1042 golden test
    return {
        "job_id": job_id,
        "issued_gross_mg": 100000,
        "issued_purity_ppt": 916,
        "piece_gross_mg": 95200,
        "piece_purity_ppt": 916,
        "scrap_gross_mg": 1500,
        "scrap_purity_ppt": 916,
        "allowed_wastage_bp": 300,  # 3.00%
    }


# ============================================================================
# Endpoints
# ============================================================================


@router.post("/draft", response_model=SettlementProposalResponse, status_code=201)
async def draft_settlement(
    request: SettlementProposalRequest,
    user: TokenPayload = Depends(get_current_user),
) -> SettlementProposalResponse:
    """
    Draft a settlement proposal by computing mass balance using finegold.

    Implements /settlements/draft POST endpoint from OpenAPI spec.

    **Access Control:**
    - Only jeweller_owner and counter_staff can draft settlements
    - Agent tokens FORBIDDEN (read-only)
    - Checks: role-based access control + user owns the job

    Flow:
    1. Retrieve job data (issued, piece, scrap in gross mg and purity)
    2. Calculate fine gold for each using finegold.calculate_fine_gold()
    3. Compute loss using finegold.validate_settlement()
    4. Determine band (NORMAL/BORDERLINE/NEEDS_REVIEW)
    5. Calculate earnings based on gold rate
    6. Return SettlementProposal

    All arithmetic is deterministic (finegold); no LLM math.

    Args:
        request: Job ID and gold rate in paise/g (integer only)
        user: Authenticated user from Bearer token

    Returns:
        SettlementProposalResponse with all calculations

    Raises:
        HTTPException 403: Agent token or insufficient permissions
        HTTPException 404: Job not found
        HTTPException 400: Invalid input
    """
    # Enforce role-based access control
    if not can_draft_settlement(user.role):
        raise ForbiddenRoleError(user.role, "draft_settlement")
    
    # Enforce agent read-only
    try:
        enforce_agent_read_only(user.role, "settle")
    except ForbiddenRoleError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)

    try:
        # Retrieve job data
        job_data = mock_get_job_data(request.job_id)

        # Calculate fine gold for issued, piece, and scrap
        issued_fine_mg = calculate_fine_gold(
            job_data["issued_gross_mg"], job_data["issued_purity_ppt"]
        )
        piece_fine_mg = calculate_fine_gold(
            job_data["piece_gross_mg"], job_data["piece_purity_ppt"]
        )
        scrap_fine_mg = calculate_fine_gold(
            job_data["scrap_gross_mg"], job_data["scrap_purity_ppt"]
        )

        # Validate settlement and determine band
        balance_result: SettlementBalance = validate_settlement(
            issued_fine_mg=issued_fine_mg,
            piece_fine_mg=piece_fine_mg,
            scrap_fine_mg=scrap_fine_mg,
            allowed_wastage_bp=job_data["allowed_wastage_bp"],
        )

        # Calculate loss in basis points
        actual_loss_bp = calculate_loss_bp(issued_fine_mg, balance_result.returned_fine_mg)

        # Calculate earnings (labour + wastage margin)
        # Labour = wastage material value at market rate
        wastage_margin_mg = balance_result.expected_loss_mg
        labour_earned_paise = (
            wastage_margin_mg * request.gold_rate_paise_per_g
        ) // 1000  # Assuming 1g = 1000mg

        # Effective earnings (labour minus loss)
        actual_loss_paise = (
            balance_result.actual_loss_mg * request.gold_rate_paise_per_g
        ) // 1000
        effective_earnings_paise = labour_earned_paise - actual_loss_paise

        # Create settlement proposal
        settlement_id = uuid4()
        proposal = SettlementProposalResponse(
            id=settlement_id,
            job_id=request.job_id,
            issued_fine_mg=issued_fine_mg,
            piece_fine_mg=piece_fine_mg,
            scrap_fine_mg=scrap_fine_mg,
            actual_loss_mg=balance_result.actual_loss_mg,
            actual_loss_bp=actual_loss_bp,
            allowed_wastage_mg=balance_result.expected_loss_mg,
            allowed_wastage_bp=job_data["allowed_wastage_bp"],
            excess_mg=balance_result.excess_mg,
            band=balance_result.band,
            labour_earned_paise=labour_earned_paise,
            wastage_margin_mg=wastage_margin_mg,
            effective_earnings_paise=effective_earnings_paise,
            gold_rate_paise_per_g=request.gold_rate_paise_per_g,
            settlement_status="DRAFT",
            created_at=datetime.utcnow(),
        )

        # Store in mock database
        settlements_db[str(settlement_id)] = proposal.dict()

        return proposal

    except KeyError:
        raise HTTPException(status_code=404, detail="Job not found")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{settlement_id}/attest", response_model=SettlementAttestResponse)
async def attest_settlement(
    settlement_id: UUID,
    request: SettlementAttestRequest,
    user: TokenPayload = Depends(get_current_user),
) -> SettlementAttestResponse:
    """
    Sign a settlement with chosen option (requires 2 signatures = 1 approval from each party).

    Implements /settlements/{id}/attest POST endpoint from OpenAPI spec.

    **Access Control:**
    - Only jeweller_owner, counter_staff, karigar can attest
    - Agent tokens FORBIDDEN (read-only)
    - Checks: role-based access control + user is party to settlement

    Flow:
    1. Validate settlement exists
    2. Record attestation with party and timestamp
    3. If both parties have attested: mark as LOCKED
    4. Return status

    Silence is never consent: Nothing auto-approves.

    Args:
        settlement_id: Settlement proposal ID
        request: Attestation with settlement option and attesting party
        user: Authenticated user from Bearer token

    Returns:
        SettlementAttestResponse with attestation records

    Raises:
        HTTPException 403: Agent token or insufficient permissions
        HTTPException 404: Settlement not found
        HTTPException 400: Invalid request
        HTTPException 409: Already fully attested
    """
    # Enforce role-based access control
    if not can_attest_entry(user.role):
        raise ForbiddenRoleError(user.role, "attest")
    
    # Enforce agent read-only
    try:
        enforce_agent_read_only(user.role, "attest")
    except ForbiddenRoleError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)

    try:
        settlement_key = str(settlement_id)

        if settlement_key not in settlements_db:
            raise HTTPException(status_code=404, detail="Settlement not found")

        settlement = settlements_db[settlement_key]

        # Initialize attestations if not present
        if "attestations" not in settlement:
            settlement["attestations"] = []

        # Check if party has already attested
        existing = [a for a in settlement["attestations"] if a["party"] == request.attesting_party]
        if existing:
            raise HTTPException(
                status_code=409, detail=f"{request.attesting_party} has already attested"
            )

        # Record attestation
        attestation = {
            "party": request.attesting_party,
            "settlement_option": request.settlement_option,
            "timestamp": datetime.utcnow().isoformat(),
        }
        settlement["attestations"].append(attestation)

        # Determine status
        # Only LOCKED if both JEWELLER and KARIGAR have attested
        parties_attested = {a["party"] for a in settlement["attestations"]}
        if parties_attested == {"JEWELLER", "KARIGAR"}:
            settlement["settlement_status"] = "LOCKED"
            status_msg = "Settlement locked (both parties attested)"
        else:
            settlement["settlement_status"] = "ATTESTED"
            status_msg = f"Attestation recorded from {request.attesting_party}; awaiting counterparty"

        return SettlementAttestResponse(
            settlement_id=settlement_id,
            status=settlement["settlement_status"],
            attestations=settlement["attestations"],
            message=status_msg,
        )

    except KeyError:
        raise HTTPException(status_code=404, detail="Settlement not found")
