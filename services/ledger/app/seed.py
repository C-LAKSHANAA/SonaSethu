"""
Demo data, created through the SAME ledger rules real users go through (blind captures, both
signatures, hash chain, finegold maths). Nothing here is a hard-coded result.

Demo logins (only when DEMO_LOGIN_CODE is set, and only for these seeded numbers):
  9000000001 Ravi Jewellers owner     9000000002 counter staff     9000000003 karigar Manjunath K.
  9000000004 Manjunath's helper       9000000005 refiner           9000000006 Ravi's agent (read/draft only)
  9000000007 karigar Abdul Rahim      9000000011 Sri Lakshmi Gold owner   9000000021 Kaveri Ornaments owner
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import hisaab, ledger
from .auth import Caller
from .models import Job, KarigarLink, Lot, Milestone, Party, Payment, Scale, Shop, ShopPrior

log = logging.getLogger("sonasetu.seed")
DEMO_RATE = 1325000  # Rs 13,250.00 per g fine


def _party(db: Session, phone: str, name: str, role: str, shop: Shop | None = None, **kw) -> Party:
    p = Party(phone=phone, name=name, role=role, shop_id=shop.id if shop else None, is_demo=True, **kw)
    db.add(p)
    db.flush()
    return p


def _job(db: Session, shop: Shop, owner: Party, karigar: Party, ref: str, customer: str, design: str, category: str,
         occasion: str, bp: int = 300, rate: int = 45000, track: str | None = None) -> Job:
    j = Job(shop_id=shop.id, ref=ref, customer_name=customer, design=design, category=category, occasion_date=occasion,
            karigar_id=karigar.id, allowed_wastage_bp=bp, labour_rate_paise_per_g=rate, created_by=owner.id,
            track_token=track)
    db.add(j)
    db.flush()
    ledger.add_milestones(db, j)
    db.flush()
    return j


def _weigh(db: Session, shop_side: Caller, karigar: Caller, job: Job, entry_type: str, gross: int, purity: int, scale: Scale,
           stones: tuple[int, int] = (0, 0), karigar_off_by: int = 0) -> None:
    body = {"job_id": job.id, "entry_type": entry_type, "value_mg": gross, "stone_count": stones[0], "stone_mg": stones[1],
            "purity_ppt": purity, "source": "PHOTO_OCR", "scale_id": scale.id}
    e = ledger.submit_capture(db, shop_side, body)
    ledger.submit_capture(db, karigar, {**body, "entry_id": e.id, "scale_id": None, "source": "VOICE", "value_mg": gross + karigar_off_by})
    if e.status == "MISMATCH":  # a demo of the history: re-weigh together
        ledger.submit_capture(db, shop_side, {**body, "entry_id": e.id})
        ledger.submit_capture(db, karigar, {**body, "entry_id": e.id, "scale_id": None, "source": "VOICE"})
    ledger.attest_entry(db, shop_side, e.id)
    ledger.attest_entry(db, karigar, e.id)


def _settle(db: Session, shop_side: Caller, karigar: Caller, job: Job, option: str | None, pay: bool) -> None:
    st = hisaab.draft(db, shop_side, job.id, DEMO_RATE, "IBJA 999 PM (demo rate)")
    hisaab.attest(db, karigar, st.id, option, None)
    hisaab.attest(db, shop_side, st.id, None, None)
    if pay:
        p = hisaab.request_upi(db, shop_side, st.id)
        hisaab.confirm_payment(db, karigar, p.id)


def _done(db: Session, job: Job, upto: int) -> None:
    now = datetime.now(timezone.utc)
    for m in db.scalars(select(Milestone).where(Milestone.job_id == job.id).order_by(Milestone.seq)):
        if m.seq < upto:
            m.status, m.done_at = "DONE", now - timedelta(days=(upto - m.seq) * 3)
        elif m.seq == upto:
            m.status = "CURRENT"


def seed_demo(db: Session) -> bool:
    if db.scalar(select(Shop.id).limit(1)):
        return False
    log.warning("Seeding demo data (SEED_DEMO=true)")
    ravi = Shop(name="Ravi Jewellers", city="Bengaluru")
    lakshmi = Shop(name="Sri Lakshmi Gold", city="Bengaluru")
    kaveri = Shop(name="Kaveri Ornaments", city="Mysuru")
    db.add_all([ravi, lakshmi, kaveri])
    db.flush()

    owner = _party(db, "+919000000001", "Ravi Kumar", "jeweller_owner", ravi)
    _party(db, "+919000000002", "Suresh (counter)", "counter_staff", ravi)
    manju = _party(db, "+919000000003", "Manjunath K.", "karigar", language="kn-IN", upi_vpa="manjunath-demo@upi")
    _party(db, "+919000000004", "Prakash (Manjunath's helper)", "karigar_helper", employer_karigar_id=manju.id)
    _party(db, "+919000000005", "Shree Refiners", "refiner")
    _party(db, "+919000000006", "Munim (Ravi's agent)", "agent", ravi)
    abdul = _party(db, "+919000000007", "Abdul Rahim", "karigar", language="hi-IN", upi_vpa="abdul-demo@upi")
    l_owner = _party(db, "+919000000011", "Lakshmi Devi", "jeweller_owner", lakshmi)
    k_owner = _party(db, "+919000000021", "Kaveri Prasad", "jeweller_owner", kaveri)

    for shop, k in [(ravi, manju), (ravi, abdul), (lakshmi, manju), (kaveri, manju)]:
        db.add(KarigarLink(shop_id=shop.id, karigar_id=k.id, capacity_hours_per_week=30 if k is manju else 40))
    scale_a = Scale(shop_id=ravi.id, name="Counter scale A (1 mg)", resolution_mg=1, last_verified_on="2026-06-10")
    scale_b = Scale(shop_id=ravi.id, name="Bench scale B (10 mg)", resolution_mg=10, last_verified_on="2026-03-02")
    l_scale = Scale(shop_id=lakshmi.id, name="Counter scale (1 mg)", resolution_mg=1, last_verified_on="2026-08-01")
    k_scale = Scale(shop_id=kaveri.id, name="Counter scale (1 mg)", resolution_mg=1, last_verified_on="2026-07-15")
    db.add_all([scale_a, scale_b, l_scale, k_scale])
    src = "Agreed by Ravi Jewellers and its karigars at onboarding (demo)"
    for shop in (ravi, lakshmi, kaveri):
        for cat, lo, hi, hrs in [("necklace", 190, 310, 40), ("chain", 120, 250, 28), ("bangle", 150, 280, 30), ("ring", 100, 250, 10),
                                 ("earrings", 150, 300, 12), ("pendant", 120, 260, 10), ("other", 150, 350, 20)]:
            db.add(ShopPrior(shop_id=shop.id, category=cat, low_bp=lo, high_bp=hi, hours_estimate=hrs, source=src if shop is ravi else f"Agreed by {shop.name} (demo)"))
    db.flush()

    O, M, A = Caller(owner, owner.role), Caller(manju, manju.role), Caller(abdul, abdul.role)
    LO, KO = Caller(l_owner, l_owner.role), Caller(k_owner, k_owner.role)

    # Signed history at Ravi Jewellers: the comparables Panch benchmarks against, and Manjunath's work record.
    for ref, piece, scrap in [("J-0931", 96480, 1450), ("J-0957", 96220, 1500), ("J-0974", 96700, 1500), ("J-1003", 95900, 1500), ("J-1019", 96350, 1500)]:
        j = _job(db, ravi, owner, manju, ref, "Walk-in customer", "Temple necklace", "necklace", "2027-01-31")
        _weigh(db, O, M, j, "ISSUE", 100000, 916, scale_a)
        _weigh(db, O, M, j, "RETURN_PIECE", piece, 916, scale_a)
        _weigh(db, O, M, j, "RETURN_SCRAP", scrap, 916, scale_a)
        _done(db, j, 5)
        _settle(db, O, M, j, "DEDUCT_AT_RATE", pay=True)

    # J-1042: issued, returned, settlement drafted and waiting for both signatures (the golden numbers).
    j1042 = _job(db, ravi, owner, manju, "J-1042", "Lakshmi R.", "Temple necklace", "necklace", "2027-02-14", track="trk_J1042_demo_8f3k2m9q")
    _weigh(db, O, M, j1042, "ISSUE", 100000, 916, scale_a, karigar_off_by=-40)  # first round mismatched by 0.040 g
    _done(db, j1042, 4)
    _weigh(db, O, M, j1042, "RETURN_PIECE", 95200, 916, scale_a)
    _weigh(db, O, M, j1042, "RETURN_SCRAP", 1500, 916, scale_a)
    hisaab.draft(db, O, j1042.id, DEMO_RATE, "IBJA 999 PM (demo rate)")
    j1042.huid = "AB12CD"

    # J-1043: new order, gold not issued yet. The live demo starts here.
    _job(db, ravi, owner, manju, "J-1043", "Asha N.", "Wedding choker", "necklace", "2027-03-08", track="trk_J1043_demo_4q7w1z2x")

    # J-1044: Abdul's piece of the same order, returned, waiting for the shop to draft the settlement.
    j1044 = _job(db, ravi, owner, abdul, "J-1044", "Lakshmi R.", "Temple necklace (pair)", "necklace", "2027-02-14", track="trk_J1044_demo_p2s8x4c1")
    _weigh(db, O, A, j1044, "ISSUE", 100000, 916, scale_a)
    _weigh(db, O, A, j1044, "RETURN_PIECE", 95200, 916, scale_a)
    _weigh(db, O, A, j1044, "RETURN_SCRAP", 1500, 916, scale_a)

    # Manjunath's work for the other two shops (his load across jewellers; each shop sees only "busy").
    j2210 = _job(db, lakshmi, l_owner, manju, "J-2210", "Meena S.", "Bangle pair", "bangle", "2027-01-20")
    _weigh(db, LO, M, j2210, "ISSUE", 50000, 916, l_scale)
    _done(db, j2210, 1)
    m = db.scalar(select(Milestone).where(Milestone.job_id == j2210.id, Milestone.name == "setting"))
    m.status, m.proposed_at = "PROPOSED", datetime.now(timezone.utc)  # "Setting done?" waiting for his yes
    j2211 = _job(db, lakshmi, l_owner, manju, "J-2211", "Meena S.", "Long haar", "necklace", "2027-01-05")
    _weigh(db, LO, M, j2211, "ISSUE", 60000, 916, l_scale)
    j1101 = _job(db, kaveri, k_owner, manju, "J-1101", "Divya P.", "Rope chain", "chain", "2027-01-08")
    _weigh(db, KO, M, j1101, "ISSUE", 40000, 916, k_scale)
    j0988 = _job(db, kaveri, k_owner, manju, "J-0988", "Divya P.", "Rope chain", "chain", "2027-01-10")
    _weigh(db, KO, M, j0988, "ISSUE", 30000, 916, k_scale)
    _weigh(db, KO, M, j0988, "RETURN_PIECE", 28800, 916, k_scale)
    _weigh(db, KO, M, j0988, "RETURN_SCRAP", 0, 916, k_scale)
    _done(db, j0988, 5)
    _settle(db, KO, M, j0988, "CARRY_FORWARD", pay=True)

    db.add(Lot(shop_id=ravi.id, ref="LOT-07", token="lot_LOT07_demo_k3m9p2v7", gross_mg=412350, job_ids=["J-1042", "J-0988"]))
    db.flush()
    log.warning("Demo data ready: %s payments", len(list(db.scalars(select(Payment)))))
    return True
