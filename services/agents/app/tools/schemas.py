"""Typed inputs and outputs of the ledger tools.

Outputs mirror contracts/openapi.yaml (branch feat/contract-day). They allow
extra fields (the ledger may add some) but every gold/money field must be a
real integer: a float or string there is rejected, not coerced.
"""
from __future__ import annotations

from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from ..intake.schemas import Milestone


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _Out(BaseModel):
    model_config = ConfigDict(extra="allow")


# ---------------------------------------------------------------- inputs
class JobIdIn(_In):
    job_id: UUID


class JobRefIn(_In):
    job_ref: str = Field(pattern=r"^J-\d{3,6}$")


class EntryIdIn(_In):
    entry_id: UUID


class KarigarIdIn(_In):
    karigar_id: UUID


class DisputeIdIn(_In):
    dispute_id: UUID


class CreateJobDraftIn(_In):
    karigar_id: UUID
    design_category: str = Field(min_length=1, max_length=80)
    design_description: Optional[str] = Field(default=None, max_length=500)
    occasion_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    customer_id: Optional[UUID] = None


class DraftEntryIn(_In):
    job_id: UUID
    entry_type: Literal["ISSUE", "RETURN_PIECE", "RETURN_SCRAP"]
    value_mg: StrictInt = Field(gt=0)
    purity_ppt: Optional[StrictInt] = Field(default=None, ge=1, le=999)
    source: Literal["VOICE", "TYPED", "PHOTO_OCR"]
    confirmed_by_party_id: UUID          # the human who said "haan" to the read-back


class DraftMilestoneIn(_In):
    job_id: UUID
    milestone_name: Milestone
    actual_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


class ReminderIn(_In):
    job_id: UUID
    reminder_type: Literal["PENDING_READING", "PENDING_SIGNATURE", "PAYMENT_DUE", "DEADLINE_RISK", "MILESTONE"]
    message: str = Field(min_length=1, max_length=500)


class SettlementDraftIn(_In):
    job_id: UUID
    gold_rate_paise_per_g: Optional[StrictInt] = Field(default=None, gt=0)


# ---------------------------------------------------------------- outputs
class Job(_Out):
    id: UUID
    jeweller_id: Optional[UUID] = None
    karigar_id: Optional[UUID] = None
    job_ref: Optional[str] = None           # PROPOSED P-4 (human job code like J-1042)
    design_category: Optional[str] = None
    occasion_date: Optional[str] = None
    status: Optional[str] = None


class JewellerBalance(_Out):
    jeweller_id: UUID
    jeweller_name: Optional[str] = None     # PROPOSED P-5 (display name)
    metal_balance_mg: StrictInt
    money_balance_paise: StrictInt


class Account(_Out):
    karigar_id: UUID
    balances_by_jeweller: list[JewellerBalance]


class Entry(_Out):
    id: UUID
    job_id: Optional[UUID] = None
    entry_type: Optional[str] = None
    gross_mg: Optional[StrictInt] = None
    purity_ppt: Optional[StrictInt] = None
    entry_status: Optional[str] = None
    entry_hash: Optional[str] = None


class SettlementProposal(_Out):
    id: UUID
    job_id: UUID
    issued_fine_mg: StrictInt
    piece_fine_mg: StrictInt
    scrap_fine_mg: StrictInt
    actual_loss_mg: StrictInt
    actual_loss_bp: StrictInt
    allowed_wastage_mg: StrictInt
    allowed_wastage_bp: StrictInt
    excess_mg: StrictInt
    labour_earned_paise: Optional[StrictInt] = None
    wastage_margin_mg: Optional[StrictInt] = None
    effective_earnings_paise: Optional[StrictInt] = None
    gold_rate_paise_per_g: Optional[StrictInt] = None
    gold_rate_source: Optional[str] = None
    settlement_status: Optional[str] = None


class Comparable(_Out):
    job_id: UUID
    loss_bp: StrictInt


class Benchmark(_Out):
    job_id: Optional[UUID] = None
    band: Literal["NORMAL", "BORDERLINE", "NEEDS_REVIEW"]
    expected_low_bp: StrictInt
    expected_high_bp: StrictInt
    actual_loss_bp: Optional[StrictInt] = None
    comparables: list[Comparable] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
    pattern_flag: bool = False


class RiskForecast(_Out):
    # p_late is a probability from D's simulation, not a gold or money value.
    p_late: float = Field(ge=0.0, le=1.0)
    expected_finish: Optional[str] = None
    drivers: list[str] = Field(default_factory=list)


class Capacity(_Out):
    level: Literal["AVAILABLE", "BUSY", "FULL"]
    utilisation_pct: Optional[StrictInt] = None


class DraftCreated(_Out):
    id: Optional[UUID] = None
    entry_id: Optional[UUID] = None
    status: Optional[str] = None


class ToolResult(BaseModel):
    """What an agent receives from a tool call."""
    tool: str
    ok: bool
    data: Any = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    verified_endpoint: bool = True      # False => endpoint is a contract PROPOSAL, not yet in openapi.yaml
