"""
Database tables.

Units are integers everywhere: *_mg milligrams, *_ppt parts per thousand, *_bp basis points,
*_paise paise. Ledger entries are append-only once LOCKED: the ORM refuses updates and deletes
of locked entries (see the listeners at the bottom); corrections are new counter-entries.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    event,
)
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


def new_id() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Shop(Base):
    __tablename__ = "shops"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(120))
    city: Mapped[str | None] = mapped_column(String(80))
    gstin: Mapped[str | None] = mapped_column(String(15))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Party(Base):
    """A person who logs in. Jeweller-side parties belong to one shop; a karigar links to many shops."""

    __tablename__ = "parties"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    phone: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(20))  # jeweller_owner|counter_staff|karigar|karigar_helper|refiner|agent
    shop_id: Mapped[str | None] = mapped_column(ForeignKey("shops.id"))
    employer_karigar_id: Mapped[str | None] = mapped_column(ForeignKey("parties.id"))  # for helpers
    language: Mapped[str] = mapped_column(String(8), default="en-IN")
    upi_vpa: Mapped[str | None] = mapped_column(String(80))
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class KarigarLink(Base):
    __tablename__ = "karigar_links"
    __table_args__ = (UniqueConstraint("shop_id", "karigar_id"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id"))
    karigar_id: Mapped[str] = mapped_column(ForeignKey("parties.id"))
    capacity_hours_per_week: Mapped[int] = mapped_column(Integer, default=48)
    status: Mapped[str] = mapped_column(String(12), default="ACTIVE")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Scale(Base):
    __tablename__ = "scales"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id"))
    name: Mapped[str] = mapped_column(String(80))
    resolution_mg: Mapped[int] = mapped_column(Integer)
    last_verified_on: Mapped[str | None] = mapped_column(String(10))


class ScaleCheck(Base):
    __tablename__ = "scale_checks"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    scale_id: Mapped[str] = mapped_column(ForeignKey("scales.id"))
    party_id: Mapped[str] = mapped_column(ForeignKey("parties.id"))
    reference_mg: Mapped[int] = mapped_column(Integer)
    reading_mg: Mapped[int] = mapped_column(Integer)
    deviation_mg: Mapped[int] = mapped_column(Integer)
    within_tolerance: Mapped[bool] = mapped_column(Boolean)
    evidence_id: Mapped[str | None] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ShopPrior(Base):
    """Expected loss range per design category, agreed by the shop and its karigars at onboarding."""

    __tablename__ = "shop_priors"
    __table_args__ = (UniqueConstraint("shop_id", "category"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id"))
    category: Mapped[str] = mapped_column(String(20))
    low_bp: Mapped[int] = mapped_column(Integer)
    high_bp: Mapped[int] = mapped_column(Integer)
    hours_estimate: Mapped[int] = mapped_column(Integer, default=40)  # typical work-hours for capacity forecasting
    source: Mapped[str] = mapped_column(String(160))


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (UniqueConstraint("shop_id", "ref"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id"), index=True)
    ref: Mapped[str] = mapped_column(String(16))
    customer_name: Mapped[str] = mapped_column(String(120))
    customer_phone: Mapped[str | None] = mapped_column(String(16))
    design: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(20))
    occasion_date: Mapped[str] = mapped_column(String(10))
    karigar_id: Mapped[str] = mapped_column(ForeignKey("parties.id"), index=True)
    status: Mapped[str] = mapped_column(String(12), default="OPEN")
    allowed_wastage_bp: Mapped[int] = mapped_column(Integer)
    labour_rate_paise_per_g: Mapped[int] = mapped_column(Integer)
    track_token: Mapped[str | None] = mapped_column(String(64), unique=True)
    huid: Mapped[str | None] = mapped_column(String(6))
    issue_density_milli: Mapped[int | None] = mapped_column(Integer)
    issue_density_unc_milli: Mapped[int | None] = mapped_column(Integer)
    created_by: Mapped[str] = mapped_column(ForeignKey("parties.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LedgerEntry(Base):
    """One movement of metal, recorded blind by both sides, signed by both, then hash-chained per shop."""

    __tablename__ = "ledger_entries"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id"), index=True)
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id"), index=True)
    entry_type: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(24), default="DRAFT")
    round: Mapped[int] = mapped_column(Integer, default=1)
    difference_mg: Mapped[int | None] = mapped_column(Integer)
    agreed: Mapped[dict | None] = mapped_column(JSON)
    history: Mapped[list] = mapped_column(JSON, default=list)
    chain_index: Mapped[int | None] = mapped_column(Integer)
    prev_hash: Mapped[str | None] = mapped_column(String(64))
    entry_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Capture(Base):
    """One party's own reading for one round. Never shown to the other side before both are in."""

    __tablename__ = "captures"
    __table_args__ = (UniqueConstraint("entry_id", "round", "side"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    entry_id: Mapped[str] = mapped_column(ForeignKey("ledger_entries.id"), index=True)
    round: Mapped[int] = mapped_column(Integer)
    side: Mapped[str] = mapped_column(String(10))  # jeweller | karigar
    party_id: Mapped[str] = mapped_column(ForeignKey("parties.id"))
    value_mg: Mapped[int] = mapped_column(Integer)
    stone_count: Mapped[int] = mapped_column(Integer, default=0)
    stone_mg: Mapped[int] = mapped_column(Integer, default=0)
    purity_ppt: Mapped[int] = mapped_column(Integer)
    source: Mapped[str] = mapped_column(String(14))
    scale_id: Mapped[str] = mapped_column(ForeignKey("scales.id"))
    evidence_id: Mapped[str | None] = mapped_column(String(36))
    client_request_id: Mapped[str | None] = mapped_column(String(64), index=True)
    captured_offline_at: Mapped[str | None] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Attestation(Base):
    """A signature: who, which side, over exactly which content (its hash)."""

    __tablename__ = "attestations"
    __table_args__ = (UniqueConstraint("subject_type", "subject_id", "side"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    subject_type: Mapped[str] = mapped_column(String(12))  # ENTRY | SETTLEMENT
    subject_id: Mapped[str] = mapped_column(String(36), index=True)
    side: Mapped[str] = mapped_column(String(10))
    party_id: Mapped[str] = mapped_column(ForeignKey("parties.id"))
    option: Mapped[str | None] = mapped_column(String(24))
    content_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Settlement(Base):
    __tablename__ = "settlements"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id"), unique=True)
    status: Mapped[str] = mapped_column(String(12), default="PROPOSED")
    numbers: Mapped[dict] = mapped_column(JSON)
    option: Mapped[str | None] = mapped_column(String(24))
    gold_rate_paise_per_g: Mapped[int] = mapped_column(Integer)
    gold_rate_source: Mapped[str] = mapped_column(String(160))
    gold_rate_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    drafted_by: Mapped[str] = mapped_column(ForeignKey("parties.id"))
    drafted_by_agent: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Payment(Base):
    __tablename__ = "payments"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    settlement_id: Mapped[str] = mapped_column(ForeignKey("settlements.id"), unique=True)
    amount_paise: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(12), default="REQUESTED")
    upi_uri: Mapped[str] = mapped_column(Text)
    requested_by: Mapped[str] = mapped_column(ForeignKey("parties.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Dispute(Base):
    __tablename__ = "disputes"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    subject_type: Mapped[str] = mapped_column(String(12))
    subject_id: Mapped[str] = mapped_column(String(36))
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id"))
    raised_by: Mapped[str] = mapped_column(ForeignKey("parties.id"))
    note: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(12), default="OPEN")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Milestone(Base):
    __tablename__ = "milestones"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id"), index=True)
    seq: Mapped[int] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(10), default="PENDING")  # PENDING | PROPOSED | DONE
    proposed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Lot(Base):
    """Dust/sweepings sent to a refiner. The refiner sees only this row, never jobs or customers."""

    __tablename__ = "lots"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id"))
    ref: Mapped[str] = mapped_column(String(16))
    token: Mapped[str] = mapped_column(String(64), unique=True)
    gross_mg: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(16), default="AWAITING_ASSAY")
    job_ids: Mapped[list] = mapped_column(JSON, default=list)
    recovered_fine_mg: Mapped[int | None] = mapped_column(Integer)
    charges_paise: Mapped[int | None] = mapped_column(Integer)
    assay_ref: Mapped[str | None] = mapped_column(String(64))
    assayed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Evidence(Base):
    __tablename__ = "evidence"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    kind: Mapped[str] = mapped_column(String(20))
    job_id: Mapped[str | None] = mapped_column(ForeignKey("jobs.id"))
    party_id: Mapped[str] = mapped_column(ForeignKey("parties.id"))
    content_type: Mapped[str] = mapped_column(String(80))
    data: Mapped[bytes] = mapped_column(LargeBinary)
    meta: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class OtpCode(Base):
    __tablename__ = "otp_codes"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    phone: Mapped[str] = mapped_column(String(16), index=True)
    code_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    used: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ProfileShare(Base):
    __tablename__ = "profile_shares"
    token: Mapped[str] = mapped_column(String(64), primary_key=True)
    party_id: Mapped[str] = mapped_column(ForeignKey("parties.id"))
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    signature: Mapped[str] = mapped_column(String(64))


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    party_id: Mapped[str | None] = mapped_column(String(36))
    role: Mapped[str | None] = mapped_column(String(20))
    action: Mapped[str] = mapped_column(String(40))
    subject_id: Mapped[str | None] = mapped_column(String(36))
    detail: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# ---------------------------------------------------------------- append-only guard


class AppendOnlyViolation(RuntimeError):
    pass


@event.listens_for(LedgerEntry, "before_update")
def _no_update_after_lock(mapper, connection, target: LedgerEntry):  # noqa: ANN001
    from sqlalchemy import inspect

    hist = inspect(target).attrs.status.history
    was_locked = (hist.deleted and hist.deleted[0] == "LOCKED") or (not hist.has_changes() and target.status == "LOCKED")
    if was_locked:
        raise AppendOnlyViolation("A locked ledger entry can never change; record a correction entry instead")


@event.listens_for(LedgerEntry, "before_delete")
def _no_delete(mapper, connection, target: LedgerEntry):  # noqa: ANN001
    raise AppendOnlyViolation("Ledger entries are never deleted")


@event.listens_for(Attestation, "before_update")
@event.listens_for(Attestation, "before_delete")
def _signatures_are_final(mapper, connection, target):  # noqa: ANN001
    raise AppendOnlyViolation("Signatures are final")
