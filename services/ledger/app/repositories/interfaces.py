"""
Repository interfaces for D's consumption.

These define the contract between A's ledger service data layer
and D's analytics and documents routers. D's routers call these
methods and receive dataclasses, never SQL.

PROPOSAL FOR D'S REVIEW: Adjust return types if needed before merging.
"""

from typing import List, Optional, Dict
from dataclasses import dataclass
from datetime import datetime, date
from uuid import UUID
from abc import ABC, abstractmethod


@dataclass
class JobSnapshot:
    """A closed job with all relevant entries."""
    job_id: UUID
    jeweller_id: UUID
    karigar_id: UUID
    design_category: str
    design_weight_band: str  # e.g., "0-10g", "10-50g"
    technique: str  # e.g., "casting", "wire", "setting"
    issued_at: datetime
    returned_at: datetime
    issued_fine_mg: int
    piece_fine_mg: int
    scrap_fine_mg: int
    pending_recoverable_mg: int
    actual_loss_mg: int
    allowed_wastage_bp: int
    purity_ppt: int


@dataclass
class MilestoneHistory:
    """Job milestones for forecasting."""
    job_id: UUID
    milestones: List[Dict]  # {name, planned_date, actual_date, duration_minutes}
    design_category: str
    technique: str


@dataclass
class OpenJob:
    """An in-progress job for capacity forecasting."""
    job_id: UUID
    due_date: date
    estimated_remaining_hours: float
    design_category: str
    technique: str


@dataclass
class DualSignedEvent:
    """An entry or settlement signed by both parties."""
    event_id: UUID
    event_type: str  # ISSUE, RETURN_PIECE, etc.
    job_id: UUID
    party_a_signed_at: datetime
    party_b_signed_at: datetime
    entry_hash: str


@dataclass
class EntryView:
    """Full entry for dispute evidence."""
    entry_id: UUID
    job_id: UUID
    entry_type: str
    gross_mg: int
    purity_ppt: int
    attestations: List[Dict]  # {party_id, signed_at, timestamp}
    evidence: List[Dict]  # {type, photo_id, voice_note_id, etc.}
    captures: List[Dict]  # {party_id, value_mg, source}


@dataclass
class SettlementView:
    """Settlement for statement PDF."""
    settlement_id: UUID
    job_id: UUID
    issued_fine_mg: int
    piece_fine_mg: int
    scrap_fine_mg: int
    pending_recoverable_mg: int
    actual_loss_mg: int
    allowed_wastage_bp: int
    labour_earned_paise: int
    wastage_margin_mg: int
    effective_earnings_paise: int
    gold_rate_paise_per_g: int
    gold_rate_source: str
    gold_rate_timestamp: datetime
    settlement_status: str
    settlement_option: Optional[str]
    attestations: List[Dict]


@dataclass
class DisputeBundle:
    """All evidence for a dispute."""
    dispute_id: UUID
    job_id: UUID
    raised_by: UUID
    raised_at: datetime
    entries: List[EntryView]
    settlements: List[SettlementView]
    milestones: List[Dict]


@dataclass
class GSTJob:
    """A job for ITC-04 GST reporting."""
    job_id: UUID
    challan_number: str
    challan_date: date
    jeweller_id: UUID
    karigar_id: UUID
    issued_fine_mg: int
    settled_at: datetime


class RepositoryInterface(ABC):
    """
    Data access layer interface.
    
    Person A implements this in services/ledger/app/repositories.py
    Person D calls these methods from analytics and documents routers.
    """

    @abstractmethod
    async def get_closed_jobs_by_category(
        self,
        jeweller_id: UUID,
        karigar_id: UUID,
        category: str,
        limit: int = 100
    ) -> List[JobSnapshot]:
        """
        Closed jobs (SETTLED or CLOSED status) for a karigar-jeweller pair,
        filtered by design category. Used for FairLoss benchmarking.
        """
        pass

    @abstractmethod
    async def get_milestone_history(
        self,
        karigar_id: UUID,
        design_category: str,
        limit: int = 50
    ) -> List[MilestoneHistory]:
        """
        Past milestone durations for a karigar by design type.
        Used for deadline forecasting.
        """
        pass

    @abstractmethod
    async def get_open_jobs(
        self,
        karigar_id: UUID
    ) -> List[OpenJob]:
        """
        All in-progress jobs for a karigar across all jewellers.
        Used for capacity radar.
        """
        pass

    @abstractmethod
    async def get_dual_signed_events(
        self,
        party_id: UUID,
        role: str,  # jeweller_owner, counter_staff, karigar, etc.
        event_types: Optional[List[str]] = None,
        limit: int = 500
    ) -> List[DualSignedEvent]:
        """
        Events where this party and their counterparty both signed.
        Used for trust profiles.
        """
        pass

    @abstractmethod
    async def get_entry(
        self,
        entry_id: UUID
    ) -> EntryView:
        """
        Full entry with captures, attestations, evidence for verification.
        """
        pass

    @abstractmethod
    async def get_settlement(
        self,
        settlement_id: UUID
    ) -> SettlementView:
        """
        Full settlement for statement PDF rendering.
        """
        pass

    @abstractmethod
    async def get_dispute_bundle(
        self,
        dispute_id: UUID
    ) -> DisputeBundle:
        """
        All evidence for a dispute: entries, milestones, readings, attestations.
        Used for dispute pack PDF.
        """
        pass

    @abstractmethod
    async def get_jobs_in_gst_period(
        self,
        jeweller_id: UUID,
        period_start: date,
        period_end: date
    ) -> List[GSTJob]:
        """
        Jobs settled in a date range, with challan info.
        Used for ITC-04 export.
        """
        pass
