"""Inputs for the document renderers. Every number arrives computed (fine gold by packages/finegold,
settlement amounts by A's settlement engine); the renderers only format and lay out."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime

GSTIN_RE = re.compile(r"^[0-9]{2}[A-Z0-9]{10}[0-9A-Z]Z[0-9A-Z]$")  # 15 characters, 'Z' at position 14
CHALLAN_RE = re.compile(r"^[A-Za-z0-9/-]{1,16}$")  # CGST Rule 55: serial number, at most 16 characters


@dataclass(frozen=True)
class Party:
    name: str
    gstin: str | None = None
    address: str | None = None
    state: str | None = None  # e.g. "Karnataka (29)"


@dataclass(frozen=True)
class Signature:
    side: str  # "jeweller" or "karigar"
    name: str
    signed_at: datetime | None  # None: not signed yet


@dataclass(frozen=True)
class ReceiptDoc:
    entry_id: str
    job_ref: str
    entry_type: str
    gross_mg: int
    stone_mg: int
    purity_ppt: int
    fine_mg: int  # from packages/finegold
    scale_id: str
    scale_label: str
    calibration_date: date | None
    jeweller: Party
    karigar: Party
    signatures: tuple[Signature, ...]
    entry_hash: str
    created_at: datetime
    demo: bool = False


@dataclass(frozen=True)
class OptionLine:
    option: str  # KARIGAR_RETURNS_METAL, DEDUCT_AT_RATE, HOLD_FOR_REFINER, CARRY_FORWARD
    metal_mg: int | None = None
    amount_paise: int | None = None


@dataclass(frozen=True)
class BenchmarkLine:
    band: str
    expected_low_bp: int
    expected_high_bp: int
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class StatementDoc:
    settlement_id: str
    job_ref: str
    design: str
    jeweller: Party
    karigar: Party
    issued_gross_mg: int
    issued_purity_ppt: int
    issued_fine_mg: int
    piece_gross_mg: int
    piece_purity_ppt: int
    piece_fine_mg: int
    scrap_gross_mg: int
    scrap_purity_ppt: int
    scrap_fine_mg: int
    pending_recoverable_mg: int
    actual_loss_mg: int
    actual_loss_bp: int
    allowed_wastage_bp: int
    allowed_wastage_mg: int
    excess_mg: int
    wastage_margin_mg: int
    labour_weight_mg: int
    labour_rate_paise_per_g: int
    labour_earned_paise: int
    effective_earnings_paise: int
    gold_rate_paise_per_g: int
    gold_rate_source: str
    gold_rate_timestamp: datetime
    settlement_status: str
    settlement_option: str | None
    options: tuple[OptionLine, ...]
    signatures: tuple[Signature, ...]
    verify_entry_id: str | None  # the SETTLEMENT ledger entry, once there is one
    benchmark: BenchmarkLine | None = None
    demo: bool = False


@dataclass(frozen=True)
class ChallanDoc:
    challan_number: str
    challan_date: date
    consigner: Party
    consignee: Party
    job_ref: str
    description: str
    hsn: str
    gross_mg: int
    stone_mg: int
    purity_ppt: int
    fine_mg: int
    value_paise: int
    return_by: date
    verify_entry_id: str
    demo: bool = False

    def __post_init__(self) -> None:
        if not CHALLAN_RE.match(self.challan_number):
            raise ValueError("challan number: 1 to 16 characters, letters, digits, '-' or '/' (CGST Rule 55)")
        if not self.consigner.gstin or not GSTIN_RE.match(self.consigner.gstin):
            raise ValueError("the consigner (jeweller) must have a valid 15-character GSTIN")
        if self.consignee.gstin and not GSTIN_RE.match(self.consignee.gstin):
            raise ValueError("the consignee GSTIN is not valid")
        if not self.consigner.address or not self.consignee.address:
            raise ValueError("a challan needs both addresses")


@dataclass(frozen=True)
class Reading:
    at: datetime
    entry_type: str
    side: str  # "jeweller" or "karigar"
    value_mg: int
    source: str  # PHOTO_OCR, VOICE, TYPED, SCALE_DEVICE
    scale_label: str | None = None


@dataclass(frozen=True)
class CheckWeight:
    at: datetime
    scale_label: str
    check_weight_mg: int
    reading_mg: int


@dataclass(frozen=True)
class Image:
    caption: str
    mime: str  # image/jpeg or image/png
    data: bytes
    taken_at: datetime | None = None


@dataclass(frozen=True)
class MilestoneLine:
    name: str
    planned_date: date | None
    actual_date: date | None
    status: str


@dataclass(frozen=True)
class VoiceNote:
    at: datetime
    side: str
    language_code: str
    transcript: str


@dataclass(frozen=True)
class DisputePackDoc:
    dispute_id: str
    job_ref: str
    raised_by_side: str  # "jeweller" or "karigar": which side asked, never a judgement
    raised_at: datetime
    jeweller: Party
    karigar: Party
    readings: tuple[Reading, ...]
    check_weights: tuple[CheckWeight, ...] = ()
    photos: tuple[Image, ...] = ()
    milestones: tuple[MilestoneLine, ...] = ()
    voice_notes: tuple[VoiceNote, ...] = ()
    verify_entry_id: str | None = None
    demo: bool = False


@dataclass(frozen=True)
class CredentialComponent:
    key: str
    value_text: str
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class CredentialDoc:
    holder_name: str
    role: str  # karigar or jeweller_owner
    issued_at: datetime
    expires_at: datetime
    components: tuple[CredentialComponent, ...]
    url: str  # the public verify link the QR encodes
    demo: bool = False


@dataclass(frozen=True)
class Itc04Return:
    """Goods received back from the job worker against one original challan (ITC-04 table 5A)."""
    received_on: date
    jw_challan_number: str | None
    jw_challan_date: date | None
    nature_of_job: str
    quantity_mg: int
    losses_mg: int


@dataclass(frozen=True)
class Itc04Job:
    """One challan sent to a job worker (ITC-04 table 4), with what came back."""
    challan_number: str
    challan_date: date
    job_worker_gstin: str | None
    job_worker_state: str
    description: str
    hsn: str
    quantity_mg: int
    taxable_value_paise: int
    goods_type: str = "Inputs"
    returns: tuple[Itc04Return, ...] = field(default_factory=tuple)
