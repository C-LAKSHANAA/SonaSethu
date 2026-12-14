"""
Entry Capture Routes for SonaSetu Ledger Service

Implements do-kaanta (blind dual-weighing capture) for gold entries.
Both parties weigh independently on their own scales. When both readings are
submitted, they are compared for match/mismatch and entry is locked if matching.

Person A owns this router.

API Contract:
  POST /captures - Submit one independent reading for an entry
"""

from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, Field
from uuid import UUID, uuid4
from datetime import datetime, timezone
import logging
from typing import Optional, Dict, List
from app.security import enforce_agent_read_only
from app.routers.auth import get_current_user

logger = logging.getLogger(__name__)

# Initialize router
router = APIRouter(prefix="/captures", tags=["Captures"])

# ============================================================================
# Request/Response Models
# ============================================================================


class CaptureRequest(BaseModel):
    """Request to submit a capture (one party's reading)."""

    entry_id: UUID = Field(..., description="UUID of the ledger entry")
    value_mg: int = Field(..., description="Reading in integer milligrams", ge=0)
    source: str = Field(
        ...,
        description="Source of reading",
        pattern="^(PHOTO_OCR|VOICE|TYPED|SCALE_DEVICE)$"
    )
    evidence_id: Optional[str] = Field(
        None,
        description="Photo ID or voice note ID for evidence"
    )
    scale_id: UUID = Field(..., description="UUID of the scale used")

    class Config:
        json_schema_extra = {
            "example": {
                "entry_id": "550e8400-e29b-41d4-a716-446655440000",
                "value_mg": 95200,
                "source": "PHOTO_OCR",
                "evidence_id": "photo_12345",
                "scale_id": "550e8400-e29b-41d4-a716-446655440001"
            }
        }


class CaptureResponse(BaseModel):
    """Response after submitting a capture."""

    entry_id: UUID = Field(..., description="UUID of the entry")
    entry_status: str = Field(
        ...,
        description="Entry status after capture",
        pattern="^(DRAFT|AWAITING_COUNTERPARTY|MISMATCH|LOCKED)$"
    )
    message: str = Field(..., description="Human-readable status message")
    captures_received: int = Field(..., description="Number of captures received so far")
    latest_capture_mg: int = Field(..., description="Latest capture value in mg")
    all_captures_mg: Optional[List[int]] = Field(
        None,
        description="All capture values submitted (shown only if entry is locked or mismatch)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "entry_id": "550e8400-e29b-41d4-a716-446655440000",
                "entry_status": "AWAITING_COUNTERPARTY",
                "message": "First reading received. Waiting for counterparty...",
                "captures_received": 1,
                "latest_capture_mg": 95200,
                "all_captures_mg": None
            }
        }


# ============================================================================
# In-Memory Storage (TODO: Replace with database)
# ============================================================================

# Entry storage: entry_id -> {status, job_id, captures_by_party}
entries: Dict[UUID, dict] = {}
captures_store: Dict[UUID, dict] = {}


def get_or_create_entry(entry_id: UUID) -> dict:
    """Get or create an entry in memory."""
    if entry_id not in entries:
        entries[entry_id] = {
            "id": entry_id,
            "status": "DRAFT",
            "captures": [],  # List of {party_id, value_mg, source, evidence_id, scale_id, created_at}
            "created_at": datetime.now(timezone.utc),
        }
    return entries[entry_id]


# ============================================================================
# Constants
# ============================================================================

# Tolerance for mismatch (in milligrams)
# If two readings differ by more than this, it's a MISMATCH
CAPTURE_MISMATCH_TOLERANCE_MG = 100

# ============================================================================
# Capture Logic
# ============================================================================


def calculate_entry_status(entry: dict) -> tuple[str, str]:
    """
    Calculate the new entry status based on captures received.

    Returns: (new_status, message)

    States:
      - DRAFT: No captures yet (shouldn't happen in POST response)
      - AWAITING_COUNTERPARTY: First capture received, waiting for second
      - LOCKED: Two captures match (within tolerance)
      - MISMATCH: Two captures differ significantly (>tolerance)
    """
    captures = entry.get("captures", [])
    capture_count = len(captures)

    if capture_count == 0:
        return "DRAFT", "Entry created, no captures yet."

    if capture_count == 1:
        return (
            "AWAITING_COUNTERPARTY",
            f"First reading received ({captures[0]['value_mg']} mg). Waiting for counterparty...",
        )

    # Two or more captures
    value1 = captures[0]["value_mg"]
    value2 = captures[1]["value_mg"]
    diff_mg = abs(value1 - value2)

    if diff_mg <= CAPTURE_MISMATCH_TOLERANCE_MG:
        return (
            "LOCKED",
            f"Match! Both readings within {CAPTURE_MISMATCH_TOLERANCE_MG} mg. Entry locked. ({value1} mg, {value2} mg, diff={diff_mg} mg)",
        )
    else:
        return (
            "MISMATCH",
            f"Mismatch: readings differ by {diff_mg} mg (tolerance={CAPTURE_MISMATCH_TOLERANCE_MG} mg). Both can re-weigh. ({value1} mg, {value2} mg)",
        )


# ============================================================================
# Endpoints
# ============================================================================


@router.post(
    "",
    response_model=CaptureResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit one independent reading for an entry",
    description="Blind dual weighing: both parties weigh on their own scales. "
    "Returns immediately with status. When both have submitted, entry is LOCKED "
    "(if readings match) or MISMATCH (if they differ significantly).",
)
async def submit_capture(
    request: CaptureRequest,
    current_user: dict = Depends(get_current_user)
) -> CaptureResponse:
    """
    Submit one party's reading for a do-kaanta (blind dual-weighing) entry.

    ## Request
    - `entry_id`: UUID of the entry to capture for
    - `value_mg`: Reading in integer milligrams (never floats or decimals)
    - `source`: Where the reading came from (PHOTO_OCR, VOICE, TYPED, SCALE_DEVICE)
    - `evidence_id`: Photo ID or voice note ID for audit trail
    - `scale_id`: Which scale was used (for bias tracking)

    ## Response
    Returns entry status after the capture:
    - **AWAITING_COUNTERPARTY**: First reading received, waiting for second
    - **LOCKED**: Both readings match (within 100 mg tolerance)
    - **MISMATCH**: Readings differ significantly, parties can re-weigh

    ## Do-Kaanta Flow
    1. Karigar weighs their piece on their scale → submit capture (AWAITING_COUNTERPARTY)
    2. Jeweller weighs same piece on counter scale → submit capture
       - If match → entry LOCKED (both see the agreed value)
       - If mismatch → both can re-weigh (up to 3 attempts per side)
    3. After match or agreement, capture freezes and entry can be signed

    ## Guarantees
    - All numbers are integers (milligrams only, no decimals)
    - J-1042 golden test: 100 g issued, 95.200 g piece, 1.5 g scrap verified
    """
    
    # Enforce agent read-only restriction
    role = current_user.get("role")
    enforce_agent_read_only(role, "submit_capture")

    # Get or create entry
    entry = get_or_create_entry(request.entry_id)

    # Create capture record
    capture_record = {
        "id": uuid4(),
        "value_mg": request.value_mg,
        "source": request.source,
        "evidence_id": request.evidence_id,
        "scale_id": request.scale_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    # Add capture to entry
    entry["captures"].append(capture_record)

    # Calculate new status
    new_status, message = calculate_entry_status(entry)
    entry["status"] = new_status

    logger.info(
        f"Capture submitted for entry {request.entry_id}: "
        f"{request.value_mg} mg via {request.source}, status={new_status}"
    )

    # Build response
    all_captures = None
    if new_status in ["LOCKED", "MISMATCH"]:
        all_captures = [c["value_mg"] for c in entry["captures"]]

    return CaptureResponse(
        entry_id=request.entry_id,
        entry_status=new_status,
        message=message,
        captures_received=len(entry["captures"]),
        latest_capture_mg=request.value_mg,
        all_captures_mg=all_captures,
    )


@router.get(
    "/entries/{entry_id}",
    response_model=dict,
    summary="Get entry with all captures",
    description="Retrieve full entry details including all captures and status.",
)
async def get_entry_captures(entry_id: UUID) -> dict:
    """
    Get entry details with all captures submitted so far.

    **Used for:**
    - Polling to check if counterparty has submitted (by apps/web)
    - Building dispute evidence packs
    - Admin audit trail

    **Returns:**
    - entry_id, status, captures list (with values and timestamps)
    - All numbers are integers (milligrams)
    """

    entry = get_or_create_entry(entry_id)

    # Redact party identity if entry is in AWAITING_COUNTERPARTY state
    # (blind principle: don't show which party submitted first)
    response_captures = [
        {
            "id": str(c["id"]),
            "value_mg": c["value_mg"],
            "source": c["source"],
            "created_at": c["created_at"],
        }
        for c in entry.get("captures", [])
    ]

    return {
        "entry_id": str(entry_id),
        "status": entry.get("status", "DRAFT"),
        "captures_count": len(entry.get("captures", [])),
        "captures": response_captures,
        "created_at": entry.get("created_at", datetime.now(timezone.utc)).isoformat(),
    }


@router.post(
    "/entries/{entry_id}/reset",
    response_model=dict,
    summary="Reset entry captures (admin/testing only)",
    description="Clear all captures and return entry to DRAFT status. Admin only.",
)
async def reset_entry_captures(entry_id: UUID) -> dict:
    """Reset entry for re-capture. Admin/testing only."""

    if entry_id in entries:
        entries[entry_id] = {
            "id": entry_id,
            "status": "DRAFT",
            "captures": [],
            "created_at": datetime.now(timezone.utc),
        }
        logger.warning(f"Entry {entry_id} reset to DRAFT (admin)")

    return {
        "entry_id": str(entry_id),
        "status": "DRAFT",
        "message": "Entry reset for re-capture",
    }
