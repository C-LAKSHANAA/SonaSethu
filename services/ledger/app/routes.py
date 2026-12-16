"""HTTP routes. Thin: validate input, check who is calling, call the ledger rules, shape the response."""

from __future__ import annotations

import json
import secrets
from datetime import date, datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import analytics, hisaab, ledger
from .auth import Caller, current_caller, human_only, jeweller_side_only, normalise_phone, request_code, verify_code
from .config import settings
from .db import get_db
from .errors import ApiError, conflict, forbidden, not_found
from .models import Evidence, Job, KarigarLink, LedgerEntry, Lot, Milestone, Party, Scale, ScaleCheck, Shop, ShopPrior

router = APIRouter()


# ---------------------------------------------------------------- auth & onboarding


class PhoneBody(BaseModel):
    phone: str


class VerifyBody(BaseModel):
    phone: str
    code: str


@router.post("/auth/request-code", tags=["auth"])
def auth_request(body: PhoneBody, db: Session = Depends(get_db)):
    request_code(db, body.phone)
    # demo_code: this deployment sends no SMS; demo accounts (and shops registered here) use the demo code.
    return {"status": "code_sent", "demo_code": settings.demo_without_sms}


@router.post("/auth/verify", tags=["auth"])
def auth_verify(body: VerifyBody, db: Session = Depends(get_db)):
    return {"token": verify_code(db, body.phone, body.code)}


class SignupBody(BaseModel):
    shop_name: str = Field(min_length=2, max_length=120)
    owner_name: str = Field(min_length=2, max_length=120)
    phone: str
    city: str | None = Field(default=None, max_length=80)
    language: Literal["en-IN", "hi-IN", "kn-IN"] = "en-IN"


@router.post("/signup/shop", tags=["auth"])
def signup_shop(body: SignupBody, db: Session = Depends(get_db)):
    """Register a new shop. The owner then logs in with an OTP like everyone else."""
    phone = normalise_phone(body.phone)
    if db.scalar(select(Party.id).where(Party.phone == phone)):
        raise conflict("ALREADY_REGISTERED", "This number already has an account. Log in instead.")
    shop = Shop(name=body.shop_name.strip(), city=body.city)
    db.add(shop)
    db.flush()
    demo = settings.demo_without_sms  # demo deployment: no SMS goes out, so the demo code logs this shop in
    db.add(Party(phone=phone, name=body.owner_name.strip(), role="jeweller_owner", shop_id=shop.id, language=body.language, is_demo=demo))
    db.add(Scale(shop_id=shop.id, name="Counter scale (1 mg)", resolution_mg=1))
    db.flush()
    request_code(db, phone)
    return {"status": "code_sent", "shop_id": shop.id, "demo_code": demo}


class InviteBody(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    phone: str
    role: Literal["karigar", "counter_staff"]
    language: Literal["en-IN", "hi-IN", "kn-IN"] = "en-IN"
    upi_vpa: str | None = Field(default=None, max_length=80, pattern=r"^[A-Za-z0-9._-]{2,256}@[A-Za-z]{2,64}$")


@router.post("/team/invite", tags=["team"])
def invite(body: InviteBody, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    """The owner adds a karigar (who may already work for other shops) or counter staff."""
    if c.role != "jeweller_owner":
        raise forbidden("Only the shop owner adds people")
    phone = normalise_phone(body.phone)
    p = db.scalar(select(Party).where(Party.phone == phone))
    if body.role == "karigar":
        if p is None:
            p = Party(phone=phone, name=body.name.strip(), role="karigar", language=body.language, upi_vpa=body.upi_vpa, is_demo=settings.demo_without_sms)
            db.add(p)
            db.flush()
        elif p.role != "karigar":
            raise conflict("ROLE_CONFLICT", "This number is registered with another role")
        if not db.scalar(select(KarigarLink.id).where(KarigarLink.shop_id == c.party.shop_id, KarigarLink.karigar_id == p.id)):
            db.add(KarigarLink(shop_id=c.party.shop_id, karigar_id=p.id))
    else:
        if p is not None:
            raise conflict("ALREADY_REGISTERED", "This number already has an account")
        p = Party(phone=phone, name=body.name.strip(), role="counter_staff", shop_id=c.party.shop_id, language=body.language, is_demo=settings.demo_without_sms)
        db.add(p)
    db.flush()
    ledger.audit(db, c, "invite", p.id, role=body.role)
    return {"party_id": p.id, "name": p.name, "role": p.role}


@router.get("/me", tags=["team"])
def me(c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    shop = db.get(Shop, c.party.shop_id) if c.party.shop_id else None
    return {"party_id": c.id, "name": c.party.name, "role": c.role, "language": c.party.language, "upi_vpa": c.party.upi_vpa, "shop": {"shop_id": shop.id, "name": shop.name} if shop else None}


class MeUpdate(BaseModel):
    language: Literal["en-IN", "hi-IN", "kn-IN"] | None = None
    upi_vpa: str | None = Field(default=None, max_length=80, pattern=r"^[A-Za-z0-9._-]{2,256}@[A-Za-z]{2,64}$")


@router.post("/me", tags=["team"])
def update_me(body: MeUpdate, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    if body.language:
        c.party.language = body.language
    if body.upi_vpa:
        if c.role != "karigar":
            raise forbidden("Only a karigar adds a UPI ID to be paid on")
        c.party.upi_vpa = body.upi_vpa
    return me(c, db)


# ---------------------------------------------------------------- shop setup


@router.get("/karigars", tags=["shop"])
def karigars(c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    if c.side != "jeweller" and c.role != "agent":
        raise forbidden()
    rows = db.scalars(select(Party).join(KarigarLink, KarigarLink.karigar_id == Party.id).where(KarigarLink.shop_id == c.party.shop_id).order_by(Party.name))
    return [{"party_id": p.id, "name": p.name} for p in rows]


@router.get("/scales", tags=["shop"])
def scales(c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    if c.side != "jeweller":
        raise forbidden()
    today = datetime.now(timezone.utc).date()
    out = []
    for s in db.scalars(select(Scale).where(Scale.shop_id == c.party.shop_id).order_by(Scale.resolution_mg)):
        checks = db.scalars(select(ScaleCheck).where(ScaleCheck.scale_id == s.id, ScaleCheck.within_tolerance.is_(True)))
        checked = any((ch.created_at.date() if ch.created_at else None) == today for ch in checks)
        out.append({"scale_id": s.id, "name": s.name, "resolution_mg": s.resolution_mg, "last_verified_on": s.last_verified_on, "checked_today": checked})
    return out


class ScaleCheckBody(BaseModel):
    scale_id: str
    reference_mg: int = Field(strict=True, gt=0)
    reading_mg: int = Field(strict=True, ge=0)
    evidence_id: str | None = None


@router.post("/scale-checks", tags=["shop"])
def scale_check(body: ScaleCheckBody, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    jeweller_side_only(c)
    s = db.get(Scale, body.scale_id)
    if s is None or s.shop_id != c.party.shop_id:
        raise not_found("Scale")
    dev = body.reading_mg - body.reference_mg
    ok = abs(dev) <= 2 * s.resolution_mg
    chk = ScaleCheck(scale_id=s.id, party_id=c.id, reference_mg=body.reference_mg, reading_mg=body.reading_mg, deviation_mg=dev, within_tolerance=ok, evidence_id=body.evidence_id)
    db.add(chk)
    db.flush()
    return {"scale_check_id": chk.id, "deviation_mg": dev, "within_tolerance": ok}


# ---------------------------------------------------------------- jobs


class Terms(BaseModel):
    allowed_wastage_bp: int = Field(strict=True, ge=0, le=2000)
    labour_rate_paise_per_g: int = Field(strict=True, ge=0, le=10_000_000)


class CreateJobBody(BaseModel):
    customer_name: str = Field(min_length=1, max_length=120)
    customer_phone: str | None = None
    design: str = Field(min_length=1, max_length=120)
    category: Literal["necklace", "chain", "bangle", "ring", "earrings", "pendant", "other"]
    occasion_date: str
    karigar_id: str
    terms: Terms

    @field_validator("occasion_date")
    @classmethod
    def _date(cls, v: str) -> str:
        date.fromisoformat(v)
        return v


@router.get("/jobs", tags=["jobs"])
def list_jobs(c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    if c.side == "karigar":
        q = select(Job).where(Job.karigar_id == c.karigar_id)
    elif c.side == "jeweller" or c.role == "agent":
        q = select(Job).where(Job.shop_id == c.party.shop_id)
    else:
        raise forbidden()
    return [ledger.job_view(db, j) for j in db.scalars(q.order_by(Job.created_at.desc()))]


@router.post("/jobs", tags=["jobs"])
def create_job(body: CreateJobBody, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    jeweller_side_only(c)
    if not db.scalar(select(KarigarLink.id).where(KarigarLink.shop_id == c.party.shop_id, KarigarLink.karigar_id == body.karigar_id)):
        raise ApiError(422, "VALIDATION_ERROR", "Unknown karigar", {"field": "karigar_id"})
    job = Job(
        shop_id=c.party.shop_id, ref=ledger.next_job_ref(db, c.party.shop_id), customer_name=body.customer_name.strip(),
        customer_phone=normalise_phone(body.customer_phone) if body.customer_phone else None, design=body.design.strip(),
        category=body.category, occasion_date=body.occasion_date, karigar_id=body.karigar_id,
        allowed_wastage_bp=body.terms.allowed_wastage_bp, labour_rate_paise_per_g=body.terms.labour_rate_paise_per_g,
        track_token="trk_" + secrets.token_urlsafe(16), created_by=c.id,
    )
    db.add(job)
    db.flush()
    ledger.add_milestones(db, job)
    ledger.audit(db, c, "create_job", job.id, ref=job.ref)
    return ledger.job_view(db, job)


@router.get("/jobs/{job_id}", tags=["jobs"])
def get_job(job_id: str, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    return ledger.job_view(db, ledger.job_for(db, c, job_id))


class ProposeMilestone(BaseModel):
    name: str


@router.post("/jobs/{job_id}/milestones/propose", tags=["jobs"])
def propose_milestone(job_id: str, body: ProposeMilestone, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    """The shop (or its agent, from the karigar's voice note) proposes a stage as done; the karigar confirms."""
    job = ledger.job_for(db, c, job_id)
    if c.side != "jeweller" and c.role != "agent":
        raise forbidden()
    m = db.scalar(select(Milestone).where(Milestone.job_id == job.id, Milestone.name == body.name))
    if m is None:
        raise not_found("Milestone")
    if m.status != "DONE":
        m.status, m.proposed_at = "PROPOSED", datetime.now(timezone.utc)
    return {"milestone_id": m.id, "status": m.status}


@router.post("/milestones/{mid}/confirm", tags=["jobs"])
def confirm_milestone(mid: str, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    if c.role != "karigar":
        raise forbidden("Only the karigar confirms his milestones")
    m = db.get(Milestone, mid)
    job = db.get(Job, m.job_id) if m else None
    if m is None or job is None or job.karigar_id != c.id or m.status != "PROPOSED":
        raise not_found("Milestone")
    m.status, m.done_at = "DONE", datetime.now(timezone.utc)
    nxt = db.scalar(select(Milestone).where(Milestone.job_id == job.id, Milestone.seq == m.seq + 1))
    if nxt and nxt.status == "PENDING":
        nxt.status = "CURRENT"
    if job.status == "ISSUED":
        job.status = "IN_PROGRESS"
    return {"milestone_id": m.id, "status": "CONFIRMED"}


# ---------------------------------------------------------------- Do-Kaanta


class CaptureBody(BaseModel):
    job_id: str
    entry_type: Literal["ISSUE", "RETURN_PIECE", "RETURN_SCRAP"]
    entry_id: str | None = None
    value_mg: int = Field(strict=True, ge=0, le=50_000_000)
    stone_count: int = Field(default=0, strict=True, ge=0, le=10_000)
    stone_mg: int = Field(default=0, strict=True, ge=0)
    purity_ppt: int = Field(strict=True, ge=1, le=1000)
    source: Literal["PHOTO_OCR", "VOICE", "TYPED", "SCALE_DEVICE"]
    scale_id: str | None = None
    evidence_id: str | None = None
    client_request_id: str | None = Field(default=None, max_length=64)
    captured_offline_at: str | None = None


@router.post("/captures", tags=["do-kaanta"])
def capture(body: CaptureBody, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    human_only(c)
    e = ledger.submit_capture(db, c, body.model_dump())
    return ledger.entry_view(db, e, c.side)


@router.get("/entries/{entry_id}", tags=["do-kaanta"])
def get_entry(entry_id: str, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    e, _ = ledger.entry_for(db, c, entry_id)
    return ledger.entry_view(db, e, c.side or "jeweller")


class AttestBody(BaseModel):
    subject_type: Literal["ENTRY"]
    subject_id: str


@router.post("/attestations", tags=["do-kaanta"])
def attest_entry(body: AttestBody, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    human_only(c)
    e = ledger.attest_entry(db, c, body.subject_id)
    return ledger.entry_view(db, e, c.side)


# ---------------------------------------------------------------- Hisaab


class DraftBody(BaseModel):
    job_id: str
    gold_rate_paise_per_g: int = Field(strict=True, ge=1, le=100_000_000)
    gold_rate_source: str = Field(default="", max_length=160)


@router.post("/settlements/draft", tags=["hisaab"])
def draft_settlement(body: DraftBody, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    st = hisaab.draft(db, c, body.job_id, body.gold_rate_paise_per_g, body.gold_rate_source)
    return hisaab.settlement_view(db, st, db.get(Job, st.job_id))


@router.get("/settlements", tags=["hisaab"])
def list_settlements(c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    jobs = list_jobs(c, db)
    return [j for j in jobs if j["settlement_id"] or j["job_status"] == "RETURNED"]


@router.get("/settlements/{sid}", tags=["hisaab"])
def get_settlement(sid: str, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    st, job = hisaab.settlement_for(db, c, sid)
    return hisaab.settlement_view(db, st, job)


class SettleAttestBody(BaseModel):
    settlement_option: Literal["KARIGAR_RETURNS_METAL", "DEDUCT_AT_RATE", "HOLD_FOR_REFINER", "CARRY_FORWARD"] | None = None
    attesting_party: Literal["JEWELLER", "KARIGAR"] | None = None  # ignored except as a cross-check: the token decides


@router.post("/settlements/{sid}/attest", tags=["hisaab"])
def attest_settlement(sid: str, body: SettleAttestBody, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    st = hisaab.attest(db, c, sid, body.settlement_option, body.attesting_party)
    return {"status": st.status}


class UpiBody(BaseModel):
    settlement_id: str


@router.post("/payments/upi-request", tags=["hisaab"])
def upi_request(body: UpiBody, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    return hisaab.payment_view(hisaab.request_upi(db, c, body.settlement_id))


@router.post("/payments/{pid}/confirm", tags=["hisaab"])
def upi_confirm(pid: str, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    return hisaab.payment_view(hisaab.confirm_payment(db, c, pid))


class DisputeBody(BaseModel):
    subject_type: Literal["SETTLEMENT", "ENTRY"]
    subject_id: str
    job_id: str
    note: str = Field(default="", max_length=2000)


@router.post("/disputes", tags=["hisaab"])
def dispute(body: DisputeBody, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    human_only(c)
    return {"dispute_id": hisaab.raise_dispute(db, c, body.model_dump()).id}


# ---------------------------------------------------------------- Mera Khata


@router.get("/me/account", tags=["khata"])
def my_account(c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    if c.side == "karigar":
        return hisaab.account(db, c)
    elif c.side == "jeweller":
        return hisaab.jeweller_pending(db, c)
    else:
        raise forbidden("Only shop or karigar can view their account")


@router.get("/me/export", tags=["khata"])
def my_export(c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    if c.side != "karigar":
        raise forbidden("Karigar only")
    from .export import account_pdf

    pdf = account_pdf(hisaab.account(db, c))
    return Response(pdf, media_type="application/pdf", headers={"content-disposition": 'attachment; filename="mera-khata.pdf"'})


# ---------------------------------------------------------------- analytics


@router.get("/analytics/benchmark", tags=["analytics"])
def get_benchmark(job_id: str, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    return analytics.benchmark(db, c, job_id)


@router.get("/analytics/capacity/{karigar_id}", tags=["analytics"])
def get_capacity(karigar_id: str, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    return analytics.capacity(db, c, karigar_id)


@router.get("/analytics/risk", tags=["analytics"])
def get_risk(job_id: str, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    return analytics.risk(db, c, job_id)


@router.get("/profiles/{party_id}", tags=["sona-patra"])
def profile(party_id: str, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    if party_id != c.id:
        raise forbidden("Only your own profile")
    p = c.party
    name = ledger.shop_name(db, p.shop_id) if p.role == "jeweller_owner" else p.name
    return {"party_id": p.id, "role": p.role, "name": name, "components": analytics.profile_components(db, p)}


class ShareBody(BaseModel):
    expires_in_days: int


@router.post("/profiles/share", tags=["sona-patra"])
def share_profile(body: ShareBody, c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    return analytics.share(db, c, body.expires_in_days)


# ---------------------------------------------------------------- evidence


MAX_EVIDENCE = 5 * 1024 * 1024


@router.post("/evidence", tags=["evidence"])
async def upload_evidence(
    kind: Literal["SCALE_PHOTO", "CHECK_WEIGHT_PHOTO", "WATER_TEST", "VOICE_NOTE"] = Form(...),
    file: UploadFile = File(...),
    job_id: str | None = Form(default=None),
    c: Caller = Depends(current_caller),
    db: Session = Depends(get_db),
):
    data = await file.read(MAX_EVIDENCE + 1)
    if len(data) > MAX_EVIDENCE:
        raise ApiError(413, "TOO_LARGE", "Files up to 5 MB")
    meta = None
    if kind == "WATER_TEST":
        meta = json.loads(data or b"{}")
        job = ledger.job_for(db, c, meta.get("job_id") or job_id or "")
        job_id = job.id
        for k in ("density_milli", "uncertainty_milli"):
            if not isinstance(meta.get(k), int):
                raise ApiError(422, "VALIDATION_ERROR", f"{k} must be an integer")
        if meta.get("stage") == "ISSUE":
            job.issue_density_milli, job.issue_density_unc_milli = meta["density_milli"], meta["uncertainty_milli"]
    elif job_id:
        ledger.job_for(db, c, job_id)
    ev = Evidence(kind=kind, job_id=job_id, party_id=c.id, content_type=file.content_type or "application/octet-stream", data=data, meta=meta)
    db.add(ev)
    db.flush()
    return {"evidence_id": ev.id, "url": ""}


# ---------------------------------------------------------------- public pages (no login)


@router.get("/public/track/{token}", tags=["public"])
def track(token: str, db: Session = Depends(get_db)):
    job = db.scalar(select(Job).where(Job.track_token == token))
    if job is None:
        raise not_found("Link")
    ms = list(db.scalars(select(Milestone).where(Milestone.job_id == job.id).order_by(Milestone.seq)))
    status_map = {"DONE": "DONE", "CURRENT": "CURRENT", "PROPOSED": "CURRENT", "PENDING": "PENDING"}
    if job.status == "OPEN":
        status_map = {k: "PENDING" for k in status_map}
    return {
        "job_ref": job.ref, "design": job.design, "jeweller_name": ledger.shop_name(db, job.shop_id),
        "occasion_date": job.occasion_date, "expected_date": analytics.due_date(job).isoformat(),
        "milestones": [{"name": m.name, "status": status_map[m.status], "done_at": ledger.iso(m.done_at)} for m in ms],
        "huid": job.huid,
    }


@router.get("/entries/{entry_id}/verify", tags=["public"])
def verify(entry_id: str, db: Session = Depends(get_db)):
    e = db.get(LedgerEntry, entry_id)
    if e is None or e.status != "LOCKED":
        raise not_found("Entry")
    return {
        "entry_id": e.id, "entry_type": e.entry_type, "entry_status": e.status, "created_at": ledger.iso(e.locked_at),
        "entry_hash": e.entry_hash, "prev_hash": e.prev_hash,
        **ledger.verify_chain(db, e),
        "attestations": [{"side": a.side, "signed_at": ledger.iso(a.created_at)} for a in ledger.attestations_of(db, "ENTRY", e.id)],
        "anchor": None,
    }


def _lot_view(db: Session, lot: Lot) -> dict:
    return {
        "lot_id": lot.id, "lot_ref": lot.ref, "jeweller_name": ledger.shop_name(db, lot.shop_id), "created_at": ledger.iso(lot.created_at),
        "gross_mg": lot.gross_mg, "status": lot.status,
        "assay": {"recovered_fine_mg": lot.recovered_fine_mg, "charges_paise": lot.charges_paise, "assayed_at": ledger.iso(lot.assayed_at)} if lot.status == "ASSAYED" else None,
    }


@router.get("/public/lots/{token}", tags=["public"])
def lot(token: str, db: Session = Depends(get_db)):
    lot = db.scalar(select(Lot).where(Lot.token == token))
    if lot is None:
        raise not_found("Link")
    return _lot_view(db, lot)


class AssayBody(BaseModel):
    recovered_fine_mg: int = Field(strict=True, ge=0)
    charges_paise: int = Field(strict=True, ge=0)
    assay_ref: str = Field(default="", max_length=64)


@router.post("/public/lots/{token}/assay", tags=["public"])
def assay(token: str, body: AssayBody, db: Session = Depends(get_db)):
    lot = db.scalar(select(Lot).where(Lot.token == token))
    if lot is None:
        raise not_found("Link")
    if lot.status == "ASSAYED":
        raise conflict("ALREADY_ASSAYED", "Assay already recorded")
    if body.recovered_fine_mg > lot.gross_mg:
        raise ApiError(422, "VALIDATION_ERROR", "Recovered fine gold cannot exceed the lot's weight", {"field": "recovered_fine_mg"})
    lot.status, lot.recovered_fine_mg, lot.charges_paise, lot.assay_ref = "ASSAYED", body.recovered_fine_mg, body.charges_paise, body.assay_ref
    lot.assayed_at = datetime.now(timezone.utc)
    ledger.audit(db, None, "assay", lot.id, recovered_fine_mg=body.recovered_fine_mg)
    return _lot_view(db, lot)


@router.get("/public/credentials/{token}", tags=["public"])
def cred(token: str, db: Session = Depends(get_db)):
    return analytics.credential(db, token)


# ---------------------------------------------------------------- shop priors (Panch's agreed table)


@router.get("/shop/priors", tags=["shop"])
def priors(c: Caller = Depends(current_caller), db: Session = Depends(get_db)):
    jeweller_side_only(c)
    return [{"category": p.category, "low_bp": p.low_bp, "high_bp": p.high_bp, "source": p.source} for p in db.scalars(select(ShopPrior).where(ShopPrior.shop_id == c.party.shop_id))]
