"""Settlement (Hisaab), payment and the karigar's account (Mera Khata), all computed from signed entries."""

from __future__ import annotations

from datetime import datetime, timezone
from urllib.parse import quote

from sqlalchemy import select
from sqlalchemy.orm import Session

from finegold import OPTIONS, compute_hisaab

from .auth import Caller
from .errors import ApiError, conflict, forbidden, not_found
from .ledger import attestations_of, audit, can_see_job, canonical_hash, iso, job_for, shop_name
from .models import Attestation, Capture, Dispute, Job, KarigarLink, LedgerEntry, Milestone, Party, Payment, Settlement


def _locked(db: Session, job_id: str, entry_type: str) -> LedgerEntry | None:
    e = db.scalar(select(LedgerEntry).where(LedgerEntry.job_id == job_id, LedgerEntry.entry_type == entry_type))
    return e if e and e.status == "LOCKED" else None


def numbers_for(db: Session, job: Job, gold_rate_paise_per_g: int):
    issue, piece, scrap = (_locked(db, job.id, t) for t in ("ISSUE", "RETURN_PIECE", "RETURN_SCRAP"))
    if not (issue and piece and scrap):
        raise conflict("NOT_RETURNED", "The piece and scrap must both be recorded and signed first")
    a, p, s = issue.agreed, piece.agreed, scrap.agreed
    try:
        return compute_hisaab(
            issued_gross_mg=a["gross_mg"], issued_stone_mg=a["stone_mg"], issued_purity_ppt=a["purity_ppt"],
            piece_gross_mg=p["gross_mg"], piece_stone_mg=p["stone_mg"], piece_purity_ppt=p["purity_ppt"],
            scrap_gross_mg=s["gross_mg"], scrap_purity_ppt=s["purity_ppt"],
            allowed_wastage_bp=job.allowed_wastage_bp, labour_rate_paise_per_g=job.labour_rate_paise_per_g,
            gold_rate_paise_per_g=gold_rate_paise_per_g,
        )
    except ValueError as e:
        raise ApiError(422, "VALIDATION_ERROR", str(e))


def draft(db: Session, c: Caller, job_id: str, rate: int, source: str) -> Settlement:
    if c.role != "agent" and c.side != "jeweller":
        raise forbidden("The shop (or its agent) drafts the settlement")
    job = job_for(db, c, job_id)
    if job.status not in ("RETURNED", "SETTLING"):
        raise conflict("NOT_RETURNED", "Nothing returned yet for this job")
    if not isinstance(rate, int) or isinstance(rate, bool) or rate < 1:
        raise ApiError(422, "VALIDATION_ERROR", "gold_rate_paise_per_g must be a whole number of paise", {"field": "gold_rate_paise_per_g"})
    source = (source or "").strip()
    if not source:
        raise ApiError(422, "VALIDATION_ERROR", "Say where the gold rate came from", {"field": "gold_rate_source"})
    h = numbers_for(db, job, rate)
    st = db.scalar(select(Settlement).where(Settlement.job_id == job.id))
    if st is not None:
        if attestations_of(db, "SETTLEMENT", st.id):
            raise conflict("ALREADY_SIGNED", "Someone has signed this settlement; raise a dispute to change it")
        st.numbers, st.gold_rate_paise_per_g, st.gold_rate_source = h.as_dict(), rate, source
        st.gold_rate_at, st.drafted_by, st.drafted_by_agent = datetime.now(timezone.utc), c.id, c.role == "agent"
        st.status = "PROPOSED"
    else:
        st = Settlement(job_id=job.id, numbers=h.as_dict(), gold_rate_paise_per_g=rate, gold_rate_source=source, drafted_by=c.id, drafted_by_agent=c.role == "agent")
        db.add(st)
    job.status = "SETTLING"
    db.flush()
    audit(db, c, "draft_settlement", st.id, rate=rate, source=source)
    return st


def _hisaab(st: Settlement):
    from finegold import Hisaab

    return Hisaab(**st.numbers)


def content_hash(st: Settlement, option: str | None) -> str:
    return canonical_hash({"numbers": st.numbers, "rate": st.gold_rate_paise_per_g, "source": st.gold_rate_source, "option": option})


def settlement_for(db: Session, c: Caller, sid: str) -> tuple[Settlement, Job]:
    st = db.get(Settlement, sid)
    if st is None:
        raise not_found("Settlement")
    job = db.get(Job, st.job_id)
    if job is None or not can_see_job(c, job):
        raise not_found("Settlement")
    return st, job


def attest(db: Session, c: Caller, sid: str, option: str | None, claimed_party: str | None) -> Settlement:
    if c.role == "agent":
        raise forbidden("Agents never sign, lock or move money")
    if c.role == "karigar_helper":
        raise forbidden("Only the karigar himself signs a settlement")
    side = c.side
    if side is None:
        raise forbidden("Only the shop or the karigar signs")
    if claimed_party is not None and claimed_party != ("JEWELLER" if side == "jeweller" else "KARIGAR"):
        raise forbidden("You can only sign for your own side")
    st, job = settlement_for(db, c, sid)
    if st.status == "DISPUTED":
        raise conflict("DISPUTED", "Settlement is under dispute")
    if st.status in ("SIGNED_BOTH", "CLOSED"):
        raise conflict("ALREADY_SIGNED", "Both have signed")
    sigs = attestations_of(db, "SETTLEMENT", st.id)
    if any(a.side == side for a in sigs):
        raise conflict("ALREADY_SIGNED", "You already signed")
    h = _hisaab(st)
    needs_option = h.excess_mg > 0
    if option is not None and option not in OPTIONS:
        raise ApiError(422, "VALIDATION_ERROR", "Unknown option", {"field": "settlement_option"})
    chosen = option or st.option
    if needs_option and not chosen:
        raise ApiError(422, "VALIDATION_ERROR", "Choose how to settle the excess", {"field": "settlement_option"})
    if not needs_option:
        chosen = None
    if st.option and chosen != st.option:
        raise conflict("OPTION_MISMATCH", "Sign the option already chosen, or raise a dispute")
    st.option = chosen
    db.add(Attestation(subject_type="SETTLEMENT", subject_id=st.id, side=side, party_id=c.id, option=chosen, content_hash=content_hash(st, chosen)))
    db.flush()
    st.status = "SIGNED_BOTH" if len(sigs) + 1 == 2 else "SIGNED_ONE"
    audit(db, c, "sign_settlement", st.id, side=side, option=chosen)
    return st


def settlement_view(db: Session, st: Settlement, job: Job) -> dict:
    h = _hisaab(st)
    karigar = db.get(Party, job.karigar_id)
    pay = db.scalar(select(Payment).where(Payment.settlement_id == st.id))
    return {
        "id": st.id,
        "job_id": job.id,
        "job_ref": job.ref,
        "jeweller_name": shop_name(db, job.shop_id),
        "karigar_name": karigar.name if karigar else None,
        "settlement_status": st.status,
        **{k: v for k, v in st.numbers.items() if k not in ("deduction_paise",)},
        "gold_rate_source": st.gold_rate_source,
        "gold_rate_timestamp": iso(st.gold_rate_at),
        "options": h.options(),
        "settlement_option": st.option,
        "payable_paise": h.payable_paise(st.option),
        "signatures": [
            {"side": a.side, "party_id": a.party_id, "option": a.option, "signed_at": iso(a.created_at)} for a in attestations_of(db, "SETTLEMENT", st.id)
        ],
        "payment": payment_view(pay) if pay else None,
        "created_at": iso(st.created_at),
        "drafted_by_agent": st.drafted_by_agent,
    }


def payment_view(p: Payment) -> dict:
    return {"payment_id": p.id, "status": p.status, "amount_paise": p.amount_paise, "upi_uri": p.upi_uri, "confirmed_at": iso(p.confirmed_at)}


def request_upi(db: Session, c: Caller, sid: str) -> Payment:
    if c.role == "agent":
        raise forbidden("Agents never move money")
    if c.side != "jeweller":
        raise forbidden("The shop asks for the payment")
    st, job = settlement_for(db, c, sid)
    if st.status not in ("SIGNED_BOTH",):
        existing = db.scalar(select(Payment).where(Payment.settlement_id == st.id))
        if existing:
            return existing
        raise conflict("NOT_SIGNED_BOTH", "Both must sign first")
    existing = db.scalar(select(Payment).where(Payment.settlement_id == st.id))
    if existing:
        return existing
    karigar = db.get(Party, job.karigar_id)
    if not karigar or not karigar.upi_vpa:
        raise conflict("NO_UPI_ID", "The karigar has not added a UPI ID yet")
    amount = _hisaab(st).payable_paise(st.option)
    if amount < 1:
        raise conflict("NOTHING_TO_PAY", "Nothing is payable for this job")
    am = f"{amount // 100}.{amount % 100:02d}"
    uri = f"upi://pay?pa={quote(karigar.upi_vpa, safe='@.')}&pn={quote(karigar.name)}&am={am}&cu=INR&tn={quote(f'SonaSetu {job.ref} labour')}"
    p = Payment(settlement_id=st.id, amount_paise=amount, upi_uri=uri, requested_by=c.id)
    db.add(p)
    db.flush()
    audit(db, c, "request_payment", p.id, amount_paise=amount)
    return p


def confirm_payment(db: Session, c: Caller, pid: str) -> Payment:
    if c.role != "karigar":
        raise forbidden("Only the karigar confirms he was paid")
    p = db.get(Payment, pid)
    if p is None:
        raise not_found("Payment")
    st = db.get(Settlement, p.settlement_id)
    job = db.get(Job, st.job_id)
    if job.karigar_id != c.id:
        raise not_found("Payment")
    if p.status != "CONFIRMED":
        p.status, p.confirmed_at = "CONFIRMED", datetime.now(timezone.utc)
        st.status, job.status = "CLOSED", "CLOSED"
        audit(db, c, "confirm_payment", p.id)
    return p


def raise_dispute(db: Session, c: Caller, body: dict) -> Dispute:
    job = job_for(db, c, body["job_id"])
    if c.side is None:
        raise forbidden("Only the shop or the karigar raises a dispute")
    d = Dispute(subject_type=body["subject_type"], subject_id=body["subject_id"], job_id=job.id, raised_by=c.id, note=(body.get("note") or "")[:2000])
    db.add(d)
    if body["subject_type"] == "SETTLEMENT":
        st = db.get(Settlement, body["subject_id"])
        if st and st.job_id == job.id and st.status not in ("CLOSED",):
            st.status = "DISPUTED"
    job.status = "DISPUTED"
    db.flush()
    audit(db, c, "dispute", d.id, subject=body["subject_id"])
    return d


# ---------------------------------------------------------------- Mera Khata


def account(db: Session, c: Caller) -> dict:
    """Everything about this karigar, across every jeweller he works for. Computed from signed records only."""
    kid = c.karigar_id
    me = db.get(Party, kid)
    jobs = list(db.scalars(select(Job).where(Job.karigar_id == kid).order_by(Job.created_at.desc())))
    shop_ids = list(dict.fromkeys([j.shop_id for j in jobs] + list(db.scalars(select(KarigarLink.shop_id).where(KarigarLink.karigar_id == kid)))))
    jewellers, pending = [], []
    for shop_id in shop_ids:
        metal = money = 0
        rows = []
        name = shop_name(db, shop_id)
        for job in (j for j in jobs if j.shop_id == shop_id):
            m, mo, timeline, pend = _job_account(db, job, name)
            metal += m
            money += mo
            pending += pend
            rows.append({"job_id": job.id, "job_ref": job.ref, "design": job.design, "job_status": job.status, "occasion_date": job.occasion_date, "timeline": timeline})
        jewellers.append({"jeweller_id": shop_id, "jeweller_name": name, "metal_balance_fine_mg": metal, "money_balance_paise": money, "jobs": rows})
    return {
        "karigar": {"party_id": kid, "name": me.name if me else ""},
        "as_of": iso(datetime.now(timezone.utc)),
        "jewellers": jewellers,
        "pending": pending,
        "totals": {"metal_fine_mg": sum(j["metal_balance_fine_mg"] for j in jewellers), "money_paise": sum(j["money_balance_paise"] for j in jewellers)},
    }


def jeweller_pending(db: Session, c: Caller) -> dict:
    """Everything pending from the jeweller's perspective: entries awaiting their reading/signature, settlements to sign, etc."""
    shop_id = c.shop_id
    if not shop_id:
        raise forbidden("Jeweller only")
    
    shop = db.get(Party, shop_id)
    jobs = list(db.scalars(select(Job).where(Job.shop_id == shop_id).order_by(Job.created_at.desc())))
    pending = []
    
    for job in jobs:
        karigar = db.get(Party, job.karigar_id) if job.karigar_id else None
        base = {
            "job_id": job.id, 
            "job_ref": job.ref, 
            "karigar_name": karigar.name if karigar else "No karigar assigned",
            "design": job.design
        }
        
        # Check entries that need jeweller's reading or signature
        entries = list(db.scalars(select(LedgerEntry).where(LedgerEntry.job_id == job.id)))
        for e in entries:
            if e.status == "LOCKED":
                continue
                
            have = set(db.scalars(select(Capture.side).where(Capture.entry_id == e.id, Capture.round == e.round)))
            sigs = attestations_of(db, "ENTRY", e.id)
            
            # Need to submit reading
            if e.status in ("DRAFT", "MISMATCH") and "jeweller" not in have:
                pending.append({
                    **base, 
                    "kind": "ENTRY_READING", 
                    "id": e.id, 
                    "entry_type": e.entry_type,
                    "created_at": iso(e.created_at)
                })
            
            # Need to sign (attestation)
            if e.status == "AWAITING_COUNTERPARTY" and not any(s.side == "jeweller" for s in sigs):
                pending.append({
                    **base, 
                    "kind": "ENTRY_SIGN", 
                    "id": e.id,
                    "entry_type": e.entry_type, 
                    "created_at": iso(e.created_at)
                })
        
        # Check milestones that karigar proposed
        for m in db.scalars(select(Milestone).where(Milestone.job_id == job.id, Milestone.status == "PROPOSED")):
            pending.append({
                **base, 
                "kind": "MILESTONE_CONFIRM", 
                "id": m.id, 
                "milestone_name": m.name,
                "created_at": iso(m.proposed_at)
            })
        
        # Check settlements that need jeweller's signature
        st = db.scalar(select(Settlement).where(Settlement.job_id == job.id))
        if st and st.status in ("PROPOSED", "SIGNED_ONE"):
            sigs = attestations_of(db, "SETTLEMENT", st.id)
            if not any(s.side == "jeweller" for s in sigs):
                pending.append({
                    **base, 
                    "kind": "SETTLEMENT_SIGN", 
                    "id": st.id, 
                    "created_at": iso(st.created_at)
                })
        
        # Check payments that need jeweller's confirmation
        if st:
            pay = db.scalar(select(Payment).where(Payment.settlement_id == st.id, Payment.status == "REQUESTED"))
            if pay:
                pending.append({
                    **base, 
                    "kind": "PAYMENT_CONFIRM", 
                    "id": pay.id,
                    "settlement_id": st.id, 
                    "created_at": iso(pay.created_at)
                })
    
    return {
        "shop": {"party_id": shop_id, "name": shop.name if shop else ""},
        "as_of": iso(datetime.now(timezone.utc)),
        "pending": pending,
    }


def _job_account(db: Session, job: Job, jeweller: str):
    """(metal_mg, money_paise, timeline, pending) for one job.

    metal > 0: gold of theirs he is holding for work in hand; metal < 0: fine gold he owes them.
    After the piece and scrap are back, only the loss beyond the agreed allowance is his to answer for.
    """
    entries = {e.entry_type: e for e in db.scalars(select(LedgerEntry).where(LedgerEntry.job_id == job.id))}
    timeline, pend = [], []
    base = {"job_id": job.id, "job_ref": job.ref, "jeweller_name": jeweller}
    issued = returned = 0
    for t in ("ISSUE", "RETURN_PIECE", "RETURN_SCRAP"):
        e = entries.get(t)
        if not e:
            continue
        for h in e.history or []:
            timeline.append({"at": iso(e.created_at), "kind": "MISMATCH", "entry_id": e.id, "gross_mg": None, "label": f"round {h['round']}"})
        a = e.agreed or {}
        sigs = attestations_of(db, "ENTRY", e.id)
        timeline.append({
            "at": iso(e.locked_at or (sigs[-1].created_at if sigs else e.created_at)), "kind": t, "entry_id": e.id,
            "entry_status": e.status, "gross_mg": a.get("gross_mg"), "fine_mg": a.get("fine_mg"),
        })
        if e.status == "LOCKED":
            if t == "ISSUE":
                issued = a["fine_mg"]
            else:
                returned += a["fine_mg"]
        else:
            have = set(db.scalars(select(Capture.side).where(Capture.entry_id == e.id, Capture.round == e.round)))
            if e.status in ("DRAFT", "MISMATCH") and "karigar" not in have:
                pend.append({**base, "kind": "ENTRY_READING", "id": e.id, "created_at": iso(e.created_at)})
            if e.status == "AWAITING_COUNTERPARTY" and not any(s.side == "karigar" for s in sigs):
                pend.append({**base, "kind": "ENTRY_SIGN", "id": e.id, "created_at": iso(e.created_at)})

    for m in db.scalars(select(Milestone).where(Milestone.job_id == job.id).order_by(Milestone.seq)):
        if m.status == "DONE" and m.done_at:
            timeline.append({"at": iso(m.done_at), "kind": "MILESTONE", "label": m.name})
        if m.status == "PROPOSED":
            pend.append({**base, "kind": "MILESTONE_CONFIRM", "id": m.id, "created_at": iso(m.proposed_at), "milestone_name": m.name})

    metal = issued - returned
    money = 0
    st = db.scalar(select(Settlement).where(Settlement.job_id == job.id))
    if job.status in ("RETURNED", "SETTLING", "CLOSED", "DISPUTED") and "RETURN_SCRAP" in entries and entries["RETURN_SCRAP"].status == "LOCKED":
        excess = max(0, (issued - returned) - _allowed(issued, job.allowed_wastage_bp))
        metal = -excess
    if st is not None:
        h = _hisaab(st)
        sigs = attestations_of(db, "SETTLEMENT", st.id)
        pay = db.scalar(select(Payment).where(Payment.settlement_id == st.id))
        if st.status in ("SIGNED_BOTH", "CLOSED"):
            metal = -h.karigar_owes_metal_mg(st.option)
            timeline.append({"at": iso(sigs[-1].created_at), "kind": "SETTLEMENT", "label": st.option or "NO_EXCESS", "amount_paise": h.payable_paise(st.option)})
            if not pay or pay.status != "CONFIRMED":
                money += h.payable_paise(st.option)
        if pay and pay.status == "CONFIRMED":
            timeline.append({"at": iso(pay.confirmed_at), "kind": "PAYMENT", "amount_paise": pay.amount_paise})
        if st.status in ("PROPOSED", "SIGNED_ONE") and not any(s.side == "karigar" for s in sigs):
            pend.append({**base, "kind": "SETTLEMENT_SIGN", "id": st.id, "created_at": iso(st.created_at)})
        if pay and pay.status == "REQUESTED":
            pend.append({**base, "kind": "PAYMENT_CONFIRM", "id": st.id, "created_at": iso(pay.created_at)})
    for d in db.scalars(select(Dispute).where(Dispute.job_id == job.id)):
        timeline.append({"at": iso(d.created_at), "kind": "DISPUTE", "label": d.note[:80] or None})
    timeline.sort(key=lambda x: x["at"] or "")
    return metal, money, timeline, pend


def _allowed(issued_fine: int, bp: int) -> int:
    from finegold import div_round_half_even

    return div_round_half_even(issued_fine * bp, 10000)
