"""
Panch (fair-loss benchmark), Muhurat (capacity and risk) and Sona Patra (profiles).

Plain, explainable rules on the ledger's own data. Every number says where it came from.
These are estimates to help people plan, never a verdict about a person.
"""

from __future__ import annotations

import hmac
import hashlib
import secrets
from datetime import date, datetime, timedelta, timezone
from statistics import median

from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import Caller
from .config import settings
from .errors import ApiError, forbidden, not_found
from .hisaab import _hisaab
from .ledger import attestations_of, iso, job_for, shop_name
from .models import Dispute, Job, KarigarLink, LedgerEntry, Milestone, Party, Payment, ProfileShare, Settlement, ShopPrior

DEFAULT_PRIOR = {"low_bp": 150, "high_bp": 350, "hours_estimate": 40, "source": "SonaSetu starting suggestion (edit in shop settings)"}
# Days held back before the occasion: delivery and fitting 2, hallmarking 3, quality check 1.
BUFFER_DAYS = 6


def _prior(db: Session, shop_id: str, category: str) -> dict:
    p = db.scalar(select(ShopPrior).where(ShopPrior.shop_id == shop_id, ShopPrior.category == category))
    if p is None:
        return {**DEFAULT_PRIOR}
    return {"low_bp": p.low_bp, "high_bp": p.high_bp, "hours_estimate": p.hours_estimate, "source": p.source}


def due_date(job: Job) -> date:
    return date.fromisoformat(job.occasion_date) - timedelta(days=BUFFER_DAYS)


def _pct(bp: int) -> str:
    return f"{bp / 100:.2f}%"


# ---------------------------------------------------------------- Panch benchmark


def benchmark(db: Session, c: Caller, job_id: str) -> dict:
    job = job_for(db, c, job_id)
    st = db.scalar(select(Settlement).where(Settlement.job_id == job.id))
    if st is None:
        raise not_found("Benchmark")
    h = _hisaab(st)
    prior = _prior(db, job.shop_id, job.category)
    low, high = prior["low_bp"], prior["high_bp"]
    loss = h.actual_loss_bp
    if loss < 0:
        band = "NEEDS_REVIEW"
    elif loss <= high:
        band = "NORMAL"
    elif loss <= high + max(50, (high - low) // 2):
        band = "BORDERLINE"
    else:
        band = "NEEDS_REVIEW"

    comps = []
    others = db.execute(
        select(Settlement, Job).join(Job, Job.id == Settlement.job_id)
        .where(Job.shop_id == job.shop_id, Job.category == job.category, Job.id != job.id, Settlement.status.in_(("SIGNED_BOTH", "CLOSED")))
        .order_by(Settlement.created_at.desc()).limit(8)
    ).all()
    for s2, j2 in others:
        n = s2.numbers
        comps.append({"job_ref": j2.ref, "category": j2.category, "weight_mg": n.get("labour_weight_mg"), "loss_bp": n["actual_loss_bp"]})

    reasons = []
    if band == "NORMAL":
        reasons.append(f"Loss of {_pct(loss)} is within the usual range of {_pct(low)} to {_pct(high)} for {job.category} work at this shop.")
    elif band == "BORDERLINE":
        reasons.append(f"Loss of {_pct(loss)} is above the usual range of {_pct(low)} to {_pct(high)} for {job.category} work at this shop.")
        reasons.append("It is close to the range, so it is marked Borderline, not Needs review.")
    else:
        reasons.append(f"Loss of {_pct(loss)} is well outside the usual range of {_pct(low)} to {_pct(high)} for {job.category} work.")
    reasons.append(f"Usual range source: {prior['source']}.")
    if h.pending_recoverable_mg == 0 and h.actual_loss_mg > 0:
        reasons.append("No dust was booked for the refiner on this job; sending sweepings for assay may recover part of the loss.")

    # A pattern is several jobs, never one: 3 of this karigar's last 5 signed jobs here above range.
    recent = db.execute(
        select(Settlement).join(Job, Job.id == Settlement.job_id)
        .where(Job.shop_id == job.shop_id, Job.karigar_id == job.karigar_id, Settlement.status.in_(("SIGNED_BOTH", "CLOSED")))
        .order_by(Settlement.created_at.desc()).limit(5)
    ).scalars().all()
    above = sum(1 for s in recent if s.numbers["actual_loss_bp"] > _prior(db, job.shop_id, job.category)["high_bp"])
    return {"band": band, "expected_low_bp": low, "expected_high_bp": high, "comparables": comps, "reasons": reasons, "pattern_flag": above >= 3}


# ---------------------------------------------------------------- Muhurat capacity


OPEN = ("OPEN", "ISSUED", "IN_PROGRESS")


def _week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


def load(db: Session, karigar_id: str, today: date | None = None) -> dict:
    """Spread each open job's remaining hours evenly over the weeks until its due date, across ALL shops."""
    today = today or datetime.now(timezone.utc).date()
    jobs = list(db.scalars(select(Job).where(Job.karigar_id == karigar_id, Job.status.in_(OPEN))))
    link = db.scalar(select(KarigarLink).where(KarigarLink.karigar_id == karigar_id))
    capacity = link.capacity_hours_per_week if link else 48
    start = _week_start(today)
    weeks = [{"week_start": (start + timedelta(weeks=i)).isoformat(), "demand_hours": 0, "jobs": []} for i in range(6)]
    for job in jobs:
        hours = _prior(db, job.shop_id, job.category)["hours_estimate"]
        done = sum(1 for m in db.scalars(select(Milestone).where(Milestone.job_id == job.id, Milestone.status == "DONE")))
        remaining = max(0, round(hours * (1 - done / 5)))
        due = max(due_date(job), today)
        n_weeks = max(1, (_week_start(due) - start).days // 7 + 1)
        per = remaining / n_weeks
        for i in range(min(n_weeks, len(weeks))):
            h = round(per)
            if h <= 0:
                continue
            weeks[i]["demand_hours"] += h
            weeks[i]["jobs"].append({"job_id": job.id, "job_ref": job.ref, "jeweller_name": shop_name(db, job.shop_id), "hours": h, "due_date": due_date(job).isoformat()})
    for w in weeks:
        pct = round(100 * w["demand_hours"] / capacity) if capacity else 0
        w["utilisation_pct"] = pct
        w["level"] = "FULL" if pct >= 100 else "BUSY" if pct >= 60 else "AVAILABLE"
    busy_until = None
    for w in weeks:
        if w["level"] != "FULL":
            break
        busy_until = (date.fromisoformat(w["week_start"]) + timedelta(days=6)).isoformat()
    level = weeks[0]["level"]
    return {"karigar_id": karigar_id, "capacity_hours_per_week": capacity, "signal": {"level": level, "busy_until": busy_until}, "weeks": weeks}


def capacity(db: Session, c: Caller, karigar_id: str) -> dict:
    if c.side == "karigar":
        if karigar_id != c.karigar_id:
            raise forbidden("Only your own load")
        return load(db, karigar_id)
    if c.side == "jeweller" or c.role == "agent":
        if not db.scalar(select(KarigarLink.id).where(KarigarLink.shop_id == c.party.shop_id, KarigarLink.karigar_id == karigar_id)):
            raise not_found("Capacity")
        full = load(db, karigar_id)
        # A jeweller sees only the coarse signal, never other shops' jobs or hours.
        return {"karigar_id": karigar_id, "signal": full["signal"]}
    raise forbidden()


def risk(db: Session, c: Caller, job_id: str) -> dict:
    job = job_for(db, c, job_id)
    due = due_date(job)
    full = load(db, job.karigar_id)
    weeks_to_due = [w for w in full["weeks"] if date.fromisoformat(w["week_start"]) <= due]
    over = [w for w in weeks_to_due if w["level"] == "FULL"]
    p = min(0.95, 0.1 + 0.25 * len(over))
    slip = 3 * len(over)
    drivers = []
    for w in over[:2]:
        drivers.append(f"The karigar is fully booked in the week of {date.fromisoformat(w['week_start']).strftime('%d %b')}.")
    if not drivers:
        drivers.append("On pace: the karigar has room before the due date.")
    drivers.append(f"Due date is {BUFFER_DAYS} days before the occasion, leaving time for hallmarking and delivery.")
    return {"job_id": job.id, "p_late": round(p, 2), "expected_finish": (due + timedelta(days=slip - 2 if slip else -2)).isoformat(), "due_date": due.isoformat(), "drivers": drivers}


# ---------------------------------------------------------------- Sona Patra


def profile_components(db: Session, party: Party) -> list[dict]:
    if party.role == "karigar":
        jobs = list(db.scalars(select(Job).where(Job.karigar_id == party.id)))
        sts = [db.scalar(select(Settlement).where(Settlement.job_id == j.id)) for j in jobs]
        done = [(j, s) for j, s in zip(jobs, sts) if s and s.status in ("SIGNED_BOTH", "CLOSED")]
        on_time = 0
        for j, _ in done:
            ret = db.scalar(select(LedgerEntry).where(LedgerEntry.job_id == j.id, LedgerEntry.entry_type == "RETURN_PIECE"))
            if ret and ret.locked_at and ret.locked_at.date() <= due_date(j):
                on_time += 1
        within = sum(1 for _, s in done if s.numbers["excess_mg"] == 0)
        disputes = db.scalars(select(Dispute).where(Dispute.job_id.in_([j.id for j in jobs]))).all() if jobs else []
        paid = sum(1 for _, s in done if (p := db.scalar(select(Payment).where(Payment.settlement_id == s.id))) and p.status == "CONFIRMED")
        n = len(done)
        pct = lambda k: f"{round(100 * k / n)}%" if n else "—"  # noqa: E731
        return [
            {"key": "jobs_completed", "value_text": f"{n} jobs", "reasons": [f"{n} jobs settled and signed by both sides on SonaSetu."]},
            {"key": "on_time_rate", "value_text": pct(on_time), "reasons": [f"{on_time} of {n} returned by the due date."]},
            {"key": "within_loss", "value_text": pct(within), "reasons": [f"{within} of {n} within the agreed wastage allowance."]},
            {"key": "disputes", "value_text": str(len(disputes)), "reasons": [f"{len(disputes)} dispute(s) raised on his jobs."]},
            {"key": "digital_payments", "value_text": f"{paid} UPI payments", "reasons": [f"{paid} labour payments received by UPI and confirmed by him."]},
        ]
    if party.role == "jeweller_owner":
        jobs = list(db.scalars(select(Job).where(Job.shop_id == party.shop_id)))
        days, same_day, settled = [], 0, 0
        for j in jobs:
            s = db.scalar(select(Settlement).where(Settlement.job_id == j.id))
            ret = db.scalar(select(LedgerEntry).where(LedgerEntry.job_id == j.id, LedgerEntry.entry_type == "RETURN_SCRAP"))
            if not s or s.status not in ("SIGNED_BOTH", "CLOSED") or not ret or not ret.locked_at:
                continue
            settled += 1
            last_sig = attestations_of(db, "SETTLEMENT", s.id)[-1].created_at
            if last_sig.date() == ret.locked_at.date():
                same_day += 1
            p = db.scalar(select(Payment).where(Payment.settlement_id == s.id))
            if p and p.confirmed_at:
                days.append((p.confirmed_at - ret.locked_at).total_seconds() / 86400)
        disputes = len(db.scalars(select(Dispute).where(Dispute.job_id.in_([j.id for j in jobs]))).all()) if jobs else 0
        return [
            {"key": "days_to_payment", "value_text": f"{median(days):.1f} days" if days else "—", "reasons": [f"Median days from return to confirmed labour payment over {len(days)} jobs."]},
            {"key": "settlement_speed", "value_text": f"Same day: {round(100 * same_day / settled)}%" if settled else "—", "reasons": [f"{same_day} of {settled} settlements signed on the day of return."]},
            {"key": "dispute_rate", "value_text": f"{round(100 * disputes / len(jobs))}%" if jobs else "—", "reasons": [f"{disputes} disputes in {len(jobs)} jobs."]},
            {"key": "wastage_honoured", "value_text": "100%", "reasons": ["Every settlement uses the wastage allowance both sides signed when the job was created."]},
        ]
    raise not_found("Profile")


def _sign(token: str, party_id: str, expires: str) -> str:
    return hmac.new(settings.jwt_secret.encode(), f"{token}|{party_id}|{expires}".encode(), hashlib.sha256).hexdigest()


def share(db: Session, c: Caller, days: int) -> dict:
    if c.role not in ("karigar", "jeweller_owner"):
        raise forbidden()
    if not isinstance(days, int) or not 1 <= days <= 90:
        raise ApiError(422, "VALIDATION_ERROR", "Choose 1 to 90 days", {"field": "expires_in_days"})
    tok = "cred_" + secrets.token_urlsafe(18)
    exp = datetime.now(timezone.utc) + timedelta(days=days)
    db.add(ProfileShare(token=tok, party_id=c.id, expires_at=exp, signature=_sign(tok, c.id, iso(exp))))
    return {"token": tok, "expires_at": iso(exp)}


def credential(db: Session, token: str) -> dict:
    s = db.get(ProfileShare, token)
    exp = s.expires_at.replace(tzinfo=timezone.utc) if s and s.expires_at.tzinfo is None else (s.expires_at if s else None)
    if s is None or exp < datetime.now(timezone.utc):
        raise not_found("Link")
    p = db.get(Party, s.party_id)
    ok = hmac.compare_digest(s.signature, _sign(s.token, s.party_id, iso(exp)))
    name = shop_name(db, p.shop_id) if p.role == "jeweller_owner" else p.name
    return {"holder_name": name, "role": p.role, "issued_at": iso(s.issued_at), "expires_at": iso(exp), "signature_ok": ok, "components": profile_components(db, p)}
