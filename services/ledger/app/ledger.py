"""
The ledger's rules, in one place.

Do-Kaanta (blind dual capture):
  - each side sends its own reading for the current round; neither sees the other's number
  - when both are in, they are compared within 2 x the scale's resolution (and purity and stone
    count must agree); a mismatch is kept in history and starts a new round
  - a match moves the entry to AWAITING_COUNTERPARTY; both sides then sign the same agreed values
  - once both have signed, the entry is LOCKED, hash-chained per shop, and can never change
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from finegold import calculate_fine_gold, net_weight_mg

from .auth import Caller
from .errors import ApiError, conflict, forbidden, not_found
from .models import Attestation, AuditLog, Capture, Job, LedgerEntry, Milestone, Party, Scale, Shop

GENESIS = "0" * 64
MILESTONES = ["casting", "setting", "polishing", "hallmarking", "delivery"]


def canonical_hash(obj: object) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()


def iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def audit(db: Session, c: Caller | None, action: str, subject_id: str | None, **detail) -> None:
    db.add(AuditLog(party_id=c.id if c else None, role=c.role if c else None, action=action, subject_id=subject_id, detail=detail or None))


# ---------------------------------------------------------------- access


def job_for(db: Session, c: Caller, job_id: str) -> Job:
    """A job the caller may see, or 404 (never 403: we don't confirm that someone else's job exists)."""
    job = db.get(Job, job_id)
    if job is None or not can_see_job(c, job):
        raise not_found("Job")
    return job


def can_see_job(c: Caller, job: Job) -> bool:
    if c.side == "jeweller" or c.role == "agent":
        return c.party.shop_id is not None and job.shop_id == c.party.shop_id
    if c.side == "karigar":
        return job.karigar_id == c.karigar_id
    return False


def entry_for(db: Session, c: Caller, entry_id: str) -> tuple[LedgerEntry, Job]:
    e = db.get(LedgerEntry, entry_id)
    if e is None:
        raise not_found("Entry")
    job = db.get(Job, e.job_id)
    if job is None or not can_see_job(c, job):
        raise not_found("Entry")
    return e, job


# ---------------------------------------------------------------- views


def capture_view(cap: Capture | None) -> dict | None:
    if cap is None:
        return None
    return {
        "value_mg": cap.value_mg,
        "stone_count": cap.stone_count,
        "stone_mg": cap.stone_mg,
        "purity_ppt": cap.purity_ppt,
        "source": cap.source,
        "scale_id": cap.scale_id,
        "evidence_id": cap.evidence_id,
        "captured_at": iso(cap.created_at),
    }


def attestations_of(db: Session, subject_type: str, subject_id: str) -> list[Attestation]:
    return list(db.scalars(select(Attestation).where(Attestation.subject_type == subject_type, Attestation.subject_id == subject_id).order_by(Attestation.created_at)))


def round_captures(db: Session, e: LedgerEntry) -> dict[str, Capture]:
    caps = db.scalars(select(Capture).where(Capture.entry_id == e.id, Capture.round == e.round))
    return {cap.side: cap for cap in caps}


def entry_view(db: Session, e: LedgerEntry, side: str) -> dict:
    """What ONE side may see. The other side's reading is never included."""
    caps = round_captures(db, e)
    other = "karigar" if side == "jeweller" else "jeweller"
    return {
        "entry_id": e.id,
        "job_id": e.job_id,
        "entry_type": e.entry_type,
        "entry_status": e.status,
        "round": e.round,
        "my_side": side,
        "my_capture": capture_view(caps.get(side)) if e.status in ("DRAFT",) else capture_view(caps.get(side)),
        "counterparty_submitted": other in caps,
        "difference_mg": e.difference_mg if e.status == "MISMATCH" else None,
        "agreed": e.agreed if e.status in ("AWAITING_COUNTERPARTY", "LOCKED") else None,
        "history": e.history or [],
        "attestations": [
            {"party_id": a.party_id, "side": a.side, "signed_at": iso(a.created_at)} for a in attestations_of(db, "ENTRY", e.id)
        ],
    }


def job_view(db: Session, job: Job) -> dict:
    from .models import Settlement

    entries = {e.entry_type: e for e in db.scalars(select(LedgerEntry).where(LedgerEntry.job_id == job.id))}
    karigar = db.get(Party, job.karigar_id)
    settlement = db.scalar(select(Settlement).where(Settlement.job_id == job.id))
    locked = {t for t, e in entries.items() if e.status == "LOCKED"}
    if "ISSUE" not in locked:
        stage = "ISSUE"
    elif "RETURN_PIECE" not in locked:
        stage = "RETURN_PIECE"
    elif "RETURN_SCRAP" not in locked:
        stage = "RETURN_SCRAP"
    elif job.status == "CLOSED":
        stage = "DONE"
    else:
        stage = "SETTLE"
    return {
        "stage": stage,
        "job_id": job.id,
        "job_ref": job.ref,
        "customer_name": job.customer_name,
        "design": job.design,
        "category": job.category,
        "occasion_date": job.occasion_date,
        "karigar_id": job.karigar_id,
        "karigar_name": karigar.name if karigar else "",
        "job_status": job.status,
        "terms": {"allowed_wastage_bp": job.allowed_wastage_bp, "labour_rate_paise_per_g": job.labour_rate_paise_per_g},
        "issue_entry_id": entries["ISSUE"].id if "ISSUE" in entries else None,
        "return_entry_id": entries["RETURN_PIECE"].id if "RETURN_PIECE" in entries else None,
        "scrap_entry_id": entries["RETURN_SCRAP"].id if "RETURN_SCRAP" in entries else None,
        "settlement_id": settlement.id if settlement else None,
        "issue_density": (
            {"density_milli": job.issue_density_milli, "uncertainty_milli": job.issue_density_unc_milli or 0}
            if job.issue_density_milli
            else None
        ),
        "track_token": job.track_token,
        "huid": job.huid,
    }


# ---------------------------------------------------------------- capture


ENTRY_ORDER = {"ISSUE": ("OPEN",), "RETURN_PIECE": ("ISSUED", "IN_PROGRESS"), "RETURN_SCRAP": ("ISSUED", "IN_PROGRESS")}


def submit_capture(db: Session, c: Caller, body: dict) -> LedgerEntry:
    side = c.side
    if side is None:
        raise forbidden("Only the shop or the karigar records readings")
    job = job_for(db, c, body["job_id"])
    entry_type = body["entry_type"]
    if entry_type not in ENTRY_ORDER:
        raise ApiError(422, "VALIDATION_ERROR", "Readings can be recorded for ISSUE, RETURN_PIECE or RETURN_SCRAP", {"field": "entry_type"})

    # idempotency: a retried offline reading is recorded once
    crid = body.get("client_request_id")
    if crid:
        prior = db.scalar(select(Capture).where(Capture.client_request_id == crid, Capture.party_id == c.id))
        if prior:
            return db.get(LedgerEntry, prior.entry_id)

    if body.get("entry_id"):
        e = db.get(LedgerEntry, body["entry_id"])
        if e is None or e.job_id != job.id:
            raise not_found("Entry")
    else:
        e = db.scalar(select(LedgerEntry).where(LedgerEntry.job_id == job.id, LedgerEntry.entry_type == entry_type))
        if e is None:
            if side != "jeweller":
                raise conflict("NOT_STARTED", "The shop starts each weighing; ask them to record their reading")
            if job.status not in ENTRY_ORDER[entry_type]:
                raise conflict("WRONG_STAGE", f"This job is {job.status}; {entry_type} is not the next step")
            if entry_type != "ISSUE":
                issue = db.scalar(select(LedgerEntry).where(LedgerEntry.job_id == job.id, LedgerEntry.entry_type == "ISSUE"))
                if issue is None or issue.status != "LOCKED":
                    raise conflict("WRONG_STAGE", "The gold has not been issued yet")
                if entry_type == "RETURN_SCRAP":
                    piece = db.scalar(select(LedgerEntry).where(LedgerEntry.job_id == job.id, LedgerEntry.entry_type == "RETURN_PIECE"))
                    if piece is None or piece.status != "LOCKED":
                        raise conflict("WRONG_STAGE", "Record the finished piece first")
            e = LedgerEntry(job_id=job.id, shop_id=job.shop_id, entry_type=entry_type, status="DRAFT", round=1, history=[])
            db.add(e)
            db.flush()
    if e.entry_type != entry_type:
        raise ApiError(422, "VALIDATION_ERROR", "entry_type does not match this entry", {"field": "entry_type"})
    if e.status == "LOCKED":
        raise conflict("ALREADY_LOCKED", "Entry is already locked")
    if e.status == "AWAITING_COUNTERPARTY":
        raise conflict("ALREADY_MATCHED", "Readings already match; review and sign")

    caps = round_captures(db, e)
    if side in caps:
        raise conflict("ALREADY_CAPTURED", "You already sent a reading for this round")

    stone_count, stone_mg = int(body.get("stone_count") or 0), int(body.get("stone_mg") or 0)
    if stone_mg > body["value_mg"]:
        raise ApiError(422, "VALIDATION_ERROR", "Stones cannot weigh more than the piece", {"field": "stone_mg"})
    scale_id = body.get("scale_id")
    if side == "jeweller":
        scale = db.get(Scale, scale_id) if scale_id else None
        if scale is None or scale.shop_id != job.shop_id:
            raise ApiError(422, "VALIDATION_ERROR", "Choose one of your shop's scales", {"field": "scale_id"})
    else:
        # the karigar reads the shop's scale: use the shop's scale for this round, else the last one used
        mine = caps.get("jeweller") or db.scalar(
            select(Capture).where(Capture.entry_id == e.id, Capture.side == "jeweller").order_by(Capture.created_at.desc())
        )
        scale_id = mine.scale_id if mine else db.scalar(select(Scale.id).where(Scale.shop_id == job.shop_id).order_by(Scale.resolution_mg))
        if scale_id is None:
            raise conflict("NO_SCALE", "The shop has no scale set up yet")

    if e.status == "MISMATCH":
        e.status = "DRAFT"
        e.difference_mg = None
    cap = Capture(
        entry_id=e.id,
        round=e.round,
        side=side,
        party_id=c.id,
        value_mg=body["value_mg"],
        stone_count=stone_count,
        stone_mg=stone_mg,
        purity_ppt=body["purity_ppt"],
        source=body["source"],
        scale_id=scale_id,
        evidence_id=body.get("evidence_id"),
        client_request_id=crid,
        captured_offline_at=body.get("captured_offline_at"),
    )
    db.add(cap)
    db.flush()
    audit(db, c, "capture", e.id, round=e.round, side=side)
    _compare(db, e)
    return e


def _compare(db: Session, e: LedgerEntry) -> None:
    caps = round_captures(db, e)
    j, k = caps.get("jeweller"), caps.get("karigar")
    if not j or not k:
        return
    resolution = max(db.get(Scale, j.scale_id).resolution_mg, db.get(Scale, k.scale_id).resolution_mg)
    diff = k.value_mg - j.value_mg
    same = (
        abs(diff) <= 2 * resolution
        and abs(k.stone_mg - j.stone_mg) <= 2 * resolution
        and j.purity_ppt == k.purity_ppt
        and j.stone_count == k.stone_count
    )
    if same:
        # The shop's reading is the agreed one (both within tolerance, on the shop's calibrated scale).
        net = net_weight_mg(j.value_mg, j.stone_mg)
        e.agreed = {
            "gross_mg": j.value_mg,
            "stone_count": j.stone_count,
            "stone_mg": j.stone_mg,
            "purity_ppt": j.purity_ppt,
            "net_mg": net,
            "fine_mg": calculate_fine_gold(net, j.purity_ppt),
            "scale_id": j.scale_id,
        }
        e.status = "AWAITING_COUNTERPARTY"
    else:
        magnitude = abs(diff) or abs(k.stone_mg - j.stone_mg) or 1
        e.history = [*(e.history or []), {"round": e.round, "outcome": "MISMATCH", "difference_mg": magnitude}]
        e.difference_mg = magnitude
        e.status = "MISMATCH"
        e.round += 1


def attest_entry(db: Session, c: Caller, entry_id: str) -> LedgerEntry:
    e, job = entry_for(db, c, entry_id)
    side = c.side
    if side is None:
        raise forbidden("Only the shop or the karigar signs")
    if c.role == "karigar_helper":
        raise forbidden("Your karigar signs; you can record readings for him")
    if e.status == "LOCKED":
        raise conflict("ALREADY_LOCKED", "Entry is already locked")
    if e.status != "AWAITING_COUNTERPARTY":
        raise conflict("NOT_READY", "Readings have not matched yet")
    existing = {a.side for a in attestations_of(db, "ENTRY", e.id)}
    if side in existing:
        return e
    db.add(Attestation(subject_type="ENTRY", subject_id=e.id, side=side, party_id=c.id, content_hash=canonical_hash(e.agreed)))
    db.flush()
    audit(db, c, "sign_entry", e.id, side=side)
    if existing | {side} == {"jeweller", "karigar"}:
        _lock(db, e, job)
    return e


def _lock(db: Session, e: LedgerEntry, job: Job) -> None:
    last = db.scalar(
        select(LedgerEntry).where(LedgerEntry.shop_id == e.shop_id, LedgerEntry.chain_index.is_not(None)).order_by(LedgerEntry.chain_index.desc())
    )
    e.chain_index = (last.chain_index + 1) if last else 0
    e.prev_hash = last.entry_hash if last else GENESIS
    e.locked_at = datetime.now(timezone.utc)
    e.entry_hash = canonical_hash(hash_payload(db, e))
    e.status = "LOCKED"
    # job lifecycle follows the ledger
    if e.entry_type == "ISSUE":
        job.status = "ISSUED"
        first = db.scalar(select(Milestone).where(Milestone.job_id == job.id, Milestone.seq == 0))
        if first and first.status == "PENDING":
            first.status = "CURRENT"
    elif e.entry_type == "RETURN_PIECE":
        job.status = "IN_PROGRESS"
    elif e.entry_type == "RETURN_SCRAP":
        job.status = "RETURNED"


def hash_payload(db: Session, e: LedgerEntry) -> dict:
    sigs = attestations_of(db, "ENTRY", e.id)
    return {
        "entry_id": e.id,
        "job_id": e.job_id,
        "entry_type": e.entry_type,
        "agreed": e.agreed,
        "signatures": sorted([[a.side, a.party_id, a.content_hash] for a in sigs]),
        "chain_index": e.chain_index,
        "prev_hash": e.prev_hash,
        "locked_at": iso(e.locked_at),
    }


def verify_chain(db: Session, entry: LedgerEntry) -> dict:
    """Recompute every hash in this shop's chain up to the entry."""
    chain = list(
        db.scalars(
            select(LedgerEntry)
            .where(LedgerEntry.shop_id == entry.shop_id, LedgerEntry.chain_index.is_not(None), LedgerEntry.chain_index <= entry.chain_index)
            .order_by(LedgerEntry.chain_index)
        )
    )
    prev = GENESIS
    for i, x in enumerate(chain):
        if x.prev_hash != prev or canonical_hash(hash_payload(db, x)) != x.entry_hash:
            return {"chain_ok": False, "broken_at_index": i}
        prev = x.entry_hash
    return {"chain_ok": True, "broken_at_index": None}


def next_job_ref(db: Session, shop_id: str) -> str:
    """The next number after the shop's highest, so job numbers always go up (J-1001 for a new shop)."""
    highest = 1000
    for ref in db.scalars(select(Job.ref).where(Job.shop_id == shop_id)):
        tail = ref.rsplit("-", 1)[-1]
        if tail.isdigit():
            highest = max(highest, int(tail))
    return f"J-{highest + 1}"


def add_milestones(db: Session, job: Job) -> None:
    for i, name in enumerate(MILESTONES):
        db.add(Milestone(job_id=job.id, seq=i, name=name, status="PENDING"))


def shop_name(db: Session, shop_id: str) -> str:
    s = db.get(Shop, shop_id)
    return s.name if s else ""
