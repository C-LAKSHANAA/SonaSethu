"""Deterministic demo data for SonaSetu (person D, Task 1).

    python -m seed.generate [--seed 20261214] [--as-of 2026-12-14] [--out seed/out]

Writes seed/out/seed.json (everything) and seed/out/seed.sql (reference data). Load the ledger
history through the API with `python -m seed.load_via_api` so Do-Kaanta, signatures and
row-level rules are exercised.

Rules kept here:
- Weights are integer mg, purity integer ppt, percentages integer bp, money integer paise.
- Fine gold is NOT computed here: it is computed only in packages/finegold (person A).
  The seed stores what people weigh (gross, purity, stones, scrap), never derived fine values.
- The structure (who works for whom, how many jobs in which state) is fixed; the random seed
  only varies the numbers, so every scenario the demo needs exists for any seed.
- IDs are UUID v4 derived from a stable key, so they do not change between runs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import uuid
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any

from .prior import load_prior, lookup

SEED_DEFAULT = 20261214
AS_OF_DEFAULT = date(2026, 12, 14)
IST = timezone(timedelta(hours=5, minutes=30))

# ---------------------------------------------------------------------------- helpers


def stable_uuid(key: str) -> str:
    """UUID v4 (random-format) derived deterministically from a key."""
    b = bytearray(hashlib.sha256(f"sonasetu-seed:{key}".encode()).digest()[:16])
    b[6] = (b[6] & 0x0F) | 0x40
    b[8] = (b[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(b)))


def ts(d: date, hh: int, mm: int = 0) -> str:
    """Shop-local (IST) time on day d, as ISO 8601 UTC."""
    return datetime.combine(d, time(hh, mm), tzinfo=IST).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def round_to(x: int, step: int) -> int:
    """Nearest multiple of step, integers only (used for money and basis points)."""
    return (x + step // 2) // step * step


# ---------------------------------------------------------------------------- cast

JEWELLERS = [
    {"key": "ravi", "name": "Ravi Jewellers", "owner_phone": "+919000000001", "staff_name": "Ravi Jewellers counter",
     "staff_phone": "+919000000002", "gstin": "29AAAAA0001A1Z5", "pay_delay": (0, 2)},
    {"key": "lakshmi", "name": "Sri Lakshmi Gold", "owner_phone": "+919000000011", "staff_name": "Sri Lakshmi Gold counter",
     "staff_phone": "+919000000012", "gstin": "29AAAAA0002A1Z5", "pay_delay": (3, 10)},
    {"key": "kaveri", "name": "Kaveri Ornaments", "owner_phone": "+919000000021", "staff_name": "Kaveri Ornaments counter",
     "staff_phone": "+919000000022", "gstin": "29AAAAA0003A1Z5", "pay_delay": (1, 4)},
]

KARIGARS = [
    {"key": "manju", "name": "Manjunath K.", "phone": "+919000000003", "language": "kn-IN", "capacity": 48,
     "jewellers": ["ravi", "lakshmi", "kaveri"], "skills": [("necklace", "handmade"), ("bangle", "handmade")]},
    {"key": "abdul", "name": "Abdul Rahim", "phone": "+919000000031", "language": "hi-IN", "capacity": 40,
     "jewellers": ["ravi"], "skills": [("chain", "handmade"), ("chain", "machine")]},
    {"key": "suresh", "name": "Suresh Achari", "phone": "+919000000032", "language": "kn-IN", "capacity": 44,
     "jewellers": ["lakshmi", "kaveri"], "skills": [("ring", "cast"), ("pendant", "cast")]},
    {"key": "bikash", "name": "Bikash Das", "phone": "+919000000033", "language": "bn-IN", "capacity": 48,
     "jewellers": ["ravi", "kaveri"], "skills": [("necklace", "handmade"), ("earrings", "handmade")]},
    {"key": "prakash", "name": "Prakash Shet", "phone": "+919000000034", "language": "kn-IN", "capacity": 40,
     "jewellers": ["lakshmi"], "skills": [("bangle", "cast"), ("ring", "handmade")]},
    {"key": "ramesh", "name": "Ramesh Acharya", "phone": "+919000000035", "language": "kn-IN", "capacity": 40,
     "jewellers": ["kaveri"], "skills": [("earrings", "handmade"), ("pendant", "cast")]},
]

CUSTOMERS = ["Lakshmi R.", "Asha N.", "Meena S.", "Kavya P.", "Divya M.", "Shalini G.", "Pooja H.", "Anitha V.",
             "Rekha B.", "Sunita D.", "Geetha K.", "Nandini T."]

DESIGNS = {
    ("necklace", "handmade"): ["Temple necklace", "Wedding choker", "Kasu mala", "Lakshmi haram"],
    ("necklace", "cast"): ["Cast floral necklace"],
    ("chain", "handmade"): ["Rope chain", "Box chain"],
    ("chain", "machine"): ["Machine chain"],
    ("bangle", "handmade"): ["Bangle pair", "Kada"],
    ("bangle", "cast"): ["Cast bangle pair"],
    ("ring", "cast"): ["Stone ring", "Signet ring"],
    ("ring", "handmade"): ["Handmade band"],
    ("earrings", "handmade"): ["Jhumka", "Stud earrings"],
    ("pendant", "cast"): ["Lakshmi pendant", "Name pendant"],
}

WEIGHT_RANGE_MG = {
    "necklace": (40000, 120000), "chain": (12000, 60000), "bangle": (15000, 45000),
    "ring": (3000, 10000), "earrings": (4000, 16000), "pendant": (3000, 12000),
}

# (name, base hours for a ~50 g piece, working days)
TEMPLATES: dict[tuple[str, str], list[tuple[str, int, int]]] = {
    ("necklace", "handmade"): [("melting", 1, 1), ("wire_drawing", 3, 1), ("fabrication", 16, 4), ("setting", 8, 2),
                               ("filing", 4, 1), ("polishing", 4, 1), ("quality_check", 1, 1), ("hallmarking", 0, 2), ("delivery", 0, 1)],
    ("necklace", "cast"): [("melting", 1, 1), ("casting", 3, 1), ("fabrication", 8, 2), ("setting", 6, 2), ("filing", 3, 1),
                           ("polishing", 3, 1), ("quality_check", 1, 1), ("hallmarking", 0, 2), ("delivery", 0, 1)],
    ("chain", "handmade"): [("melting", 1, 1), ("wire_drawing", 4, 1), ("fabrication", 14, 3), ("polishing", 3, 1),
                            ("quality_check", 1, 1), ("hallmarking", 0, 2), ("delivery", 0, 1)],
    ("chain", "machine"): [("melting", 1, 1), ("wire_drawing", 2, 1), ("fabrication", 4, 1), ("polishing", 2, 1),
                           ("quality_check", 1, 1), ("hallmarking", 0, 2), ("delivery", 0, 1)],
    ("bangle", "handmade"): [("melting", 1, 1), ("wire_drawing", 2, 1), ("fabrication", 10, 3), ("filing", 3, 1),
                             ("polishing", 3, 1), ("quality_check", 1, 1), ("hallmarking", 0, 2), ("delivery", 0, 1)],
    ("bangle", "cast"): [("melting", 1, 1), ("casting", 3, 1), ("filing", 3, 1), ("polishing", 3, 1),
                         ("quality_check", 1, 1), ("hallmarking", 0, 2), ("delivery", 0, 1)],
    ("ring", "cast"): [("melting", 1, 1), ("casting", 2, 1), ("setting", 3, 1), ("filing", 2, 1), ("polishing", 2, 1),
                       ("quality_check", 1, 1), ("hallmarking", 0, 2), ("delivery", 0, 1)],
    ("ring", "handmade"): [("melting", 1, 1), ("fabrication", 6, 2), ("setting", 3, 1), ("filing", 2, 1), ("polishing", 2, 1),
                           ("quality_check", 1, 1), ("hallmarking", 0, 2), ("delivery", 0, 1)],
    ("earrings", "handmade"): [("melting", 1, 1), ("wire_drawing", 2, 1), ("fabrication", 8, 2), ("setting", 4, 1),
                               ("filing", 2, 1), ("polishing", 2, 1), ("quality_check", 1, 1), ("hallmarking", 0, 2), ("delivery", 0, 1)],
    ("pendant", "cast"): [("melting", 1, 1), ("casting", 2, 1), ("setting", 3, 1), ("filing", 2, 1), ("polishing", 2, 1),
                          ("quality_check", 1, 1), ("hallmarking", 0, 2), ("delivery", 0, 1)],
}

# Fixed structure: (karigar, jeweller, status, count). Numbers vary with the seed; this does not.
ALLOCATION = [
    ("manju", "ravi", "CLOSED", 3), ("manju", "lakshmi", "CLOSED", 2), ("manju", "kaveri", "CLOSED", 2),
    ("manju", "lakshmi", "IN_PROGRESS", 1), ("manju", "kaveri", "IN_PROGRESS", 1), ("manju", "ravi", "ISSUED", 1),
    ("abdul", "ravi", "CLOSED", 3), ("abdul", "ravi", "IN_PROGRESS", 1), ("abdul", "ravi", "RETURNED", 1),
    ("suresh", "lakshmi", "CLOSED", 2), ("suresh", "kaveri", "CLOSED", 2), ("suresh", "lakshmi", "ISSUED", 1),
    ("suresh", "kaveri", "DISPUTED", 1),
    ("bikash", "kaveri", "CLOSED", 4), ("bikash", "ravi", "CLOSED", 1), ("bikash", "ravi", "IN_PROGRESS", 1),
    ("prakash", "lakshmi", "CLOSED", 3), ("prakash", "lakshmi", "IN_PROGRESS", 1), ("prakash", "lakshmi", "ISSUED", 1),
    ("prakash", "lakshmi", "RETURNED", 1),
    ("ramesh", "kaveri", "CLOSED", 2), ("ramesh", "kaveri", "IN_PROGRESS", 2), ("ramesh", "kaveri", "ISSUED", 1),
]
DRIFT_PAIR = ("bikash", "kaveri")  # rising loss over consecutive jobs, for Panch's CUSUM check
DRIFT_Z = [0.2, 0.8, 1.3, 1.9]
MISMATCH_AT = {1, 8, 14}  # which returned jobs had a first-round mismatch at the counter
RATE_BASE_PAISE = 1_325_000  # DEMO gold rate, paise per g fine; not market data
GOLDEN_REF = "J-1042"


# ---------------------------------------------------------------------------- generator


class _Gen:
    def __init__(self, seed: int, as_of: date):
        self.rng = random.Random(seed)
        self.seed = seed
        self.as_of = as_of
        self.prior = load_prior()
        self.parties: list[dict[str, Any]] = []
        self.relationships: list[dict[str, Any]] = []
        self.scales: list[dict[str, Any]] = []
        self.scale_checks: list[dict[str, Any]] = []
        self.jobs: list[dict[str, Any]] = []
        self.lots: list[dict[str, Any]] = []
        self.ids: dict[str, str] = {}
        self.customer_n = 0

    # ---- cast

    def pid(self, key: str) -> str:
        return self.ids[key]

    def add_party(self, key: str, **fields: Any) -> str:
        pid = stable_uuid(f"party:{key}")
        self.ids[key] = pid
        self.parties.append({"id": pid, "language": None, "phone": None, "jeweller_id": None, "karigar_id": None,
                             "gstin": None, "capacity_hours_per_week": None, **fields})
        return pid

    def build_cast(self) -> None:
        for j in JEWELLERS:
            owner = self.add_party(j["key"], role="jeweller_owner", name=j["name"], phone=j["owner_phone"], language="kn-IN",
                                   gstin=j["gstin"], gstin_note="DEMO value, not a real registration")
            self.add_party(f"{j['key']}:staff", role="counter_staff", name=j["staff_name"], phone=j["staff_phone"],
                           language="kn-IN", jeweller_id=owner)
            for kind, res in (("counter", 1), ("bench", 10)):
                sid = stable_uuid(f"scale:{j['key']}:{kind}")
                self.ids[f"scale:{j['key']}:{kind}"] = sid
                verified = self.as_of - timedelta(days=self.rng.randint(40, 300))
                self.scales.append({"id": sid, "jeweller_id": owner, "name": f"{kind.title()} scale ({res} mg)",
                                    "resolution_mg": res, "last_verified_on": verified.isoformat()})
            # 14 mornings of check-weight readings on the counter scale
            ref = 50000 if j["key"] != "lakshmi" else 100000
            for d in range(14, 0, -1):
                day = self.as_of - timedelta(days=d)
                self.scale_checks.append({
                    "id": stable_uuid(f"check:{j['key']}:{day}"), "scale_id": self.ids[f"scale:{j['key']}:counter"],
                    "reference_mg": ref, "reading_mg": ref + self.rng.choice([-1, 0, 0, 0, 1]), "checked_at": ts(day, 9, 30)})
        for k in KARIGARS:
            kid = self.add_party(k["key"], role="karigar", name=k["name"], phone=k["phone"], language=k["language"],
                                 capacity_hours_per_week=k["capacity"])
            for jk in k["jewellers"]:
                self.relationships.append({
                    "id": stable_uuid(f"rel:{jk}:{k['key']}"), "jeweller_id": self.pid(jk), "karigar_id": kid,
                    "since_date": (self.as_of - timedelta(days=self.rng.randint(200, 2000))).isoformat()})
        self.add_party("manju:helper", role="karigar_helper", name="Kiran (helper)", phone="+919000000004",
                       language="kn-IN", karigar_id=self.pid("manju"))
        self.add_party("refiner", role="refiner", name="Shree Refinery", phone="+919000000005", language="hi-IN")

    def add_customer(self) -> str:
        n = self.customer_n
        self.customer_n += 1
        return self.add_party(f"customer:{n}", role="customer", name=CUSTOMERS[n % len(CUSTOMERS)],
                              phone=f"+91900000{2000 + n:04d}", language="kn-IN")

    # ---- numbers

    def terms(self, category: str, technique: str, weight_mg: int, purity_ppt: int) -> dict[str, int]:
        row = lookup(self.prior, category, technique, weight_mg, purity_ppt)
        assert row is not None
        return {"allowed_wastage_bp": round_to(row["mean_bp"] + 50, 25),
                "labour_rate_paise_per_g": round_to(self.rng.randint(25000, 55000), 500)}

    def piece(self, category: str) -> tuple[int, int, int, int]:
        lo, hi = WEIGHT_RANGE_MG[category]
        gross = self.rng.randint(lo, hi)
        purity = 916 if category in ("necklace", "chain", "bangle") or self.rng.random() < 0.7 else 750
        stones, stone_mg = 0, 0
        if (category in ("ring", "earrings", "pendant") and self.rng.random() < 0.6) or (category == "necklace" and self.rng.random() < 0.3):
            stones = self.rng.randint(1, 24)
            stone_mg = min(stones * self.rng.randint(20, 150), gross * 15 // 100)
        return gross, purity, stones, stone_mg

    def milestones(self, ref: str, category: str, technique: str, gross: int) -> list[dict[str, Any]]:
        # labour grows slower than weight: a 100 g piece is not twice the work of a 50 g one
        factor = min(1.5, max(0.7, (gross / 50000) ** 0.5))
        out = []
        for i, (name, hours, days) in enumerate(TEMPLATES[(category, technique)]):
            out.append({"id": stable_uuid(f"ms:{ref}:{i}"), "seq": i + 1, "name": name,
                        "hours": max(1, round(hours * factor)) if hours else 0, "days": days,
                        "planned_date": None, "status": "PENDING", "done_at": None})
        return out

    def rate(self, d: date) -> int:
        r = random.Random(f"rate:{self.seed}:{d.isoformat()}")
        return RATE_BASE_PAISE + round_to(r.randint(-20000, 20000), 100)

    def huid(self) -> str:
        return "".join(self.rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ0123456789") for _ in range(6))

    # ---- jobs

    def job_shell(self, ref: str, jk: str, kk: str, category: str, technique: str, design: str,
                  gross: int, purity: int, stones: int, stone_mg: int, status: str) -> dict[str, Any]:
        jid = stable_uuid(f"job:{ref}")
        self.ids[f"job:{ref}"] = jid
        return {
            "id": jid, "job_ref": ref, "jeweller_id": self.pid(jk), "karigar_id": self.pid(kk), "helper_id": None,
            "customer_id": self.add_customer(), "design": design, "category": category, "technique": technique,
            "occasion_date": None, "due_date": None, "job_status": status,
            "terms": self.terms(category, technique, gross, purity),
            "issue": {"gross_mg": gross, "purity_ppt": purity, "stone_count": stones, "stone_mg": stone_mg,
                      "scale_id": self.ids[f"scale:{jk}:counter"], "captured_at": None, "capture_rounds": []},
            "return": None, "milestones": self.milestones(ref, category, technique, gross),
            "settlement": None, "payment": None, "dispute": None,
            "_generator": {"target_loss_bp": None, "target_loss_z": None, "note": "generator metadata, not ledger data"},
        }

    def capture(self, job: dict[str, Any], day: date, mismatch: bool) -> None:
        g = job["issue"]["gross_mg"]
        rounds = []
        if mismatch:
            off = self.rng.choice([-40, -30, 30, 40])
            rounds.append({"jeweller_value_mg": g, "karigar_value_mg": g + off, "jeweller_source": "PHOTO_OCR",
                           "karigar_source": "VOICE", "at": ts(day, 11, 0)})
        rounds.append({"jeweller_value_mg": g, "karigar_value_mg": g,
                       "jeweller_source": self.rng.choice(["PHOTO_OCR", "TYPED"]),
                       "karigar_source": self.rng.choice(["VOICE", "TYPED", "PHOTO_OCR"]),
                       "at": ts(day, 11, 10 if mismatch else 0)})
        job["issue"]["capture_rounds"] = rounds
        job["issue"]["captured_at"] = rounds[-1]["at"]

    def loss_target(self, job: dict[str, Any], z: float) -> int:
        row = lookup(self.prior, job["category"], job["technique"], job["issue"]["gross_mg"], job["issue"]["purity_ppt"])
        target = round(row["mean_bp"] + z * row["sd_bp"])
        allowed = job["terms"]["allowed_wastage_bp"]
        if abs(target - allowed) < 5:  # keep "is there an excess?" unambiguous
            target = allowed + (6 if target >= allowed else -6)
        job["_generator"]["target_loss_bp"] = target
        job["_generator"]["target_loss_z"] = round(z, 2)
        return target

    def returned(self, job: dict[str, Any], day: date, loss_bp: int) -> None:
        i = job["issue"]
        metal = i["gross_mg"] - i["stone_mg"]
        scrap_bp = self.rng.randint(80, 250)
        scrap = metal * scrap_bp // 10000
        lost = metal * loss_bp // 10000
        pending = lost * self.rng.randint(0, 40) // 100  # estimated gold in dust; an input, not computed fine
        job["return"] = {
            "piece_gross_mg": metal - lost - scrap + i["stone_mg"], "piece_purity_ppt": i["purity_ppt"],
            "stone_count": i["stone_count"], "stone_mg": i["stone_mg"],
            "scrap_gross_mg": scrap, "scrap_purity_ppt": i["purity_ppt"],
            "pending_recoverable_mg": pending, "returned_at": ts(day, 17, 0), "huid": None,
        }

    def plan_done(self, job: dict[str, Any], start: date, upto: int | None = None) -> date:
        d = start
        for n, m in enumerate(job["milestones"]):
            if upto is not None and n >= upto:
                break
            d = d + timedelta(days=m["days"])
            m["planned_date"] = d.isoformat()
            m["status"] = "DONE"
            m["done_at"] = ts(d, 18, 0)
        return d

    def plan_pending(self, job: dict[str, Any], start: date, end: date) -> None:
        pending = [m for m in job["milestones"] if m["status"] != "DONE"]
        span = max(1, (end - start).days)
        for n, m in enumerate(pending):
            m["planned_date"] = (start + timedelta(days=min(span, (n + 1) * span // len(pending)))).isoformat()

    def settle(self, job: dict[str, Any], day: date, signers: list[str], status: str, option_pool: list[str]) -> None:
        excess = job["_generator"]["target_loss_bp"] > job["terms"]["allowed_wastage_bp"]
        option = self.rng.choice(option_pool) if excess else None
        sigs = [{"side": side, "signed_at": ts(day + timedelta(days=n), 18, 0)} for n, side in enumerate(signers)]
        job["settlement"] = {
            "settlement_status": status, "option": option,
            "rate_paise_per_g": self.rate(day), "rate_source": "DEMO rate (not market data)", "rate_fixed_at": ts(day, 18, 0),
            "signatures": sigs,
        }

    def pay(self, job: dict[str, Any], jk: str, signed_day: date) -> None:
        lo, hi = next(j["pay_delay"] for j in JEWELLERS if j["key"] == jk)
        delay = self.rng.randint(lo, hi)
        returned_day = date.fromisoformat(job["return"]["returned_at"][:10])
        paid_day = signed_day + timedelta(days=delay)
        job["payment"] = {"method": "UPI", "requested_at": ts(signed_day, 18, 30), "paid_at": ts(paid_day, 19, 0),
                          "delay_days": (paid_day - returned_day).days}

    def build_jobs(self) -> None:
        refs = iter(n for n in range(1001, 1100) if n not in (1042, 1043))
        skills = {k["key"]: k["skills"] for k in KARIGARS}
        weighed = 0  # count of returned jobs, to place the few mismatches deterministically
        drift_i = 0

        # the golden job first, then the open demo job, then the allocation table
        self.golden()
        self.open_demo_job()

        manju_open: list[dict[str, Any]] = []
        for kk, jk, status, count in ALLOCATION:
            for _ in range(count):
                ref = f"J-{next(refs)}"
                category, technique = self.rng.choice(skills[kk])
                design = self.rng.choice(DESIGNS[(category, technique)])
                gross, purity, stones, stone_mg = self.piece(category)
                job = self.job_shell(ref, jk, kk, category, technique, design, gross, purity, stones, stone_mg, status)
                if kk == "manju" and self.rng.random() < 0.3:
                    job["helper_id"] = self.pid("manju:helper")

                work_days = sum(m["days"] for m in job["milestones"])
                if status in ("CLOSED", "DISPUTED", "RETURNED"):
                    if (kk, jk) == DRIFT_PAIR and status == "CLOSED":
                        z = DRIFT_Z[drift_i]
                        issue_day = self.as_of - timedelta(days=120 - 25 * drift_i)
                        drift_i += 1
                    elif status == "DISPUTED":
                        z = 1.8  # a clear excess: the karigar disputes the settlement
                        issue_day = self.as_of - timedelta(days=work_days + self.rng.randint(3, 8))
                    else:
                        z = max(-2.0, min(2.5, self.rng.gauss(0, 1)))
                        lo = work_days + (3 if status == "CLOSED" else 2)
                        hi = 170 if status == "CLOSED" else work_days + 10
                        issue_day = self.as_of - timedelta(days=self.rng.randint(lo, max(lo, hi)))
                    self.capture(job, issue_day, mismatch=weighed in MISMATCH_AT)
                    weighed += 1
                    loss = self.loss_target(job, z)
                    returned_day = self.plan_done(job, issue_day)  # every milestone done, all in the past
                    self.returned(job, returned_day, loss)
                    job["occasion_date"] = (returned_day + timedelta(days=self.rng.randint(5, 20))).isoformat()
                    job["due_date"] = (date.fromisoformat(job["occasion_date"]) - timedelta(days=7)).isoformat()
                    if status == "CLOSED":
                        job["return"]["huid"] = self.huid()
                        self.settle(job, returned_day, ["jeweller", "karigar"], "CLOSED",
                                    ["DEDUCT_AT_RATE", "DEDUCT_AT_RATE", "CARRY_FORWARD", "KARIGAR_RETURNS_METAL"])
                        self.pay(job, jk, returned_day + timedelta(days=1))
                    elif status == "DISPUTED":
                        self.settle(job, returned_day, ["jeweller"], "DISPUTED", ["DEDUCT_AT_RATE"])
                        job["dispute"] = {"raised_by": "karigar", "raised_at": ts(returned_day + timedelta(days=1), 10, 0),
                                          "note": "My reading of the returned piece is different.", "status": "OPEN"}
                else:  # IN_PROGRESS or ISSUED: work still ahead
                    total = len(job["milestones"])
                    done_n = self.rng.randint(1, 3) if status == "IN_PROGRESS" else 0
                    done_days = sum(m["days"] for m in job["milestones"][:done_n])
                    issue_day = self.as_of - timedelta(days=done_days + self.rng.randint(1, 6))
                    self.capture(job, issue_day, mismatch=False)
                    self.plan_done(job, issue_day, upto=done_n)
                    if kk == "manju":
                        manju_open.append(job)
                        due = self.as_of + timedelta(days=self.rng.randint(12, 16))
                    else:
                        due = self.as_of + timedelta(days=self.rng.randint(20, 40))
                    job["due_date"] = due.isoformat()
                    job["occasion_date"] = (due + timedelta(days=7)).isoformat()
                    assert done_n < total
                    # Manjunath's remaining work lands in the coming week: the overload only he can see
                    if kk == "manju":
                        self.plan_pending(job, self.as_of + timedelta(days=3), self.as_of + timedelta(days=13))
                    else:
                        self.plan_pending(job, self.as_of, due)
                self.jobs.append(job)

        self.ensure_overload(manju_open)

    def week_hours(self, karigar_id: str, start: date) -> int:
        end = start + timedelta(days=7)
        return sum(m["hours"] for j in self.jobs if j["karigar_id"] == karigar_id for m in j["milestones"]
                   if m["status"] != "DONE" and m["planned_date"] and start <= date.fromisoformat(m["planned_date"]) < end)

    def ensure_overload(self, manju_open: list[dict[str, Any]]) -> None:
        """Manjunath's work from all three jewellers piles into the coming week (as_of + 7), so he is
        over his own capacity there. Pull later milestones forward until that is true, for any seed."""
        kid = self.pid("manju")
        cap = next(k["capacity"] for k in KARIGARS if k["key"] == "manju")
        week = self.as_of + timedelta(days=7)
        later = sorted((m for j in [*manju_open, *(x for x in self.jobs if x["job_ref"] == "J-1043")] for m in j["milestones"]
                        if m["status"] != "DONE" and m["hours"] and date.fromisoformat(m["planned_date"]) >= week + timedelta(days=7)),
                       key=lambda m: (m["planned_date"], m["id"]))
        while self.week_hours(kid, week) <= cap and later:
            later.pop(0)["planned_date"] = (week + timedelta(days=6)).isoformat()
        if self.week_hours(kid, week) <= cap:
            raise AssertionError("could not build the overloaded week for the multi-jeweller karigar")
        # this week stays within capacity (busy); what does not fit slips to the week after the overload,
        # past some due dates: exactly what the risk forecast should flag
        this_week = sorted((m for j in manju_open for m in j["milestones"] if m["status"] != "DONE" and m["hours"]
                            and self.as_of <= date.fromisoformat(m["planned_date"]) < week),
                           key=lambda m: (m["planned_date"], m["id"]), reverse=True)
        while self.week_hours(kid, self.as_of) > cap and this_week:
            this_week.pop(0)["planned_date"] = (week + timedelta(days=7)).isoformat()
        # keep the overload plausible (about 1.25x his week): slide extra work one more week out,
        # but never so much that the coming week drops back under capacity
        movable = sorted((m for j in [*manju_open, *(x for x in self.jobs if x["job_ref"] == "J-1043")]
                          for m in j["milestones"] if m["status"] != "DONE" and m["hours"]
                          and week <= date.fromisoformat(m["planned_date"]) < week + timedelta(days=7)),
                         key=lambda m: (m["planned_date"], m["id"]), reverse=True)
        for m in movable:
            load = self.week_hours(kid, week)
            if load <= cap * 5 // 4:
                break
            if load - m["hours"] > cap:
                m["planned_date"] = (week + timedelta(days=7)).isoformat()
        jewellers_in_week = {j["jeweller_id"] for j in self.jobs if j["karigar_id"] == kid for m in j["milestones"]
                             if m["status"] != "DONE" and m["planned_date"] and week <= date.fromisoformat(m["planned_date"]) < week + timedelta(days=7)}
        if len(jewellers_in_week) != 3:
            raise AssertionError("the overloaded week must mix work from all three jewellers")

    def golden(self) -> None:
        """J-1042 exactly as plan section 3.6: issued 100000 mg @916, piece 95200 @916, scrap 1500 @916, 300 bp."""
        ref = GOLDEN_REF
        job = self.job_shell(ref, "ravi", "manju", "necklace", "handmade", "Temple necklace", 100000, 916, 0, 0, "SETTLING")
        job["terms"] = {"allowed_wastage_bp": 300, "labour_rate_paise_per_g": 45000}
        issue_day = date(2026, 11, 20) if self.as_of == AS_OF_DEFAULT else self.as_of - timedelta(days=24)
        self.capture(job, issue_day, mismatch=False)
        job["issue"]["capture_rounds"][-1]["jeweller_source"] = "PHOTO_OCR"
        job["issue"]["capture_rounds"][-1]["karigar_source"] = "VOICE"
        returned_day = self.plan_done(job, issue_day)
        returned_day = min(returned_day, self.as_of - timedelta(days=2))
        job["return"] = {"piece_gross_mg": 95200, "piece_purity_ppt": 916, "stone_count": 0, "stone_mg": 0,
                         "scrap_gross_mg": 1500, "scrap_purity_ppt": 916, "pending_recoverable_mg": 0,
                         "returned_at": ts(returned_day, 17, 0), "huid": None}
        job["occasion_date"] = "2027-02-14"
        job["due_date"] = "2027-02-07"
        job["_generator"]["target_loss_bp"] = 330
        job["_generator"]["target_loss_z"] = 1.33
        job["settlement"] = {"settlement_status": "PROPOSED", "option": None, "rate_paise_per_g": RATE_BASE_PAISE,
                             "rate_source": "DEMO rate (not market data)", "rate_fixed_at": None, "signatures": []}
        self.jobs.append(job)

    def open_demo_job(self) -> None:
        """J-1043: created, nothing weighed yet (the issue demo starts here)."""
        job = self.job_shell("J-1043", "ravi", "manju", "necklace", "handmade", "Wedding choker", 100000, 916, 0, 0, "OPEN")
        job["terms"] = {"allowed_wastage_bp": 300, "labour_rate_paise_per_g": 45000}
        job["due_date"] = (self.as_of + timedelta(days=15)).isoformat()
        job["occasion_date"] = (self.as_of + timedelta(days=22)).isoformat()
        job["issue"]["capture_rounds"] = []
        self.plan_pending(job, self.as_of + timedelta(days=7), self.as_of + timedelta(days=20))
        self.jobs.append(job)

    def build_lots(self) -> None:
        for jk, n, assayed in (("ravi", 7, True), ("kaveri", 8, False)):
            covered = [j for j in self.jobs if j["jeweller_id"] == self.pid(jk) and j["job_status"] == "CLOSED"
                       and j["return"]["pending_recoverable_mg"] > 0][:4]
            created = self.as_of - timedelta(days=12 if assayed else 3)
            lot = {"id": stable_uuid(f"lot:{jk}:{n}"), "lot_ref": f"LOT-{n:02d}", "jeweller_id": self.pid(jk),
                   "refiner_id": self.pid("refiner"), "created_at": ts(created, 16, 0),
                   "gross_mg": self.rng.randint(300000, 500000), "job_ids": [j["id"] for j in covered], "assay": None}
            if assayed:
                pending_total = sum(j["return"]["pending_recoverable_mg"] for j in covered)
                lot["assay"] = {"recovered_fine_mg": max(1, pending_total * self.rng.randint(80, 105) // 100),
                                "charges_paise": round_to(self.rng.randint(100000, 200000), 500),
                                "assay_ref": f"AR-{self.rng.randint(1000, 9999)}", "assayed_at": ts(created + timedelta(days=7), 15, 0)}
            self.lots.append(lot)

    def contract_names(self) -> None:
        """Rename to contracts/schema.sql column names and add the timestamps it requires.
        Fields with no column yet stay under their own names; seed/contract_gaps.py lists them."""
        onboarded = ts(self.as_of - timedelta(days=2100), 10, 0)
        staff_of = {p["jeweller_id"]: p["id"] for p in self.parties if p["role"] == "counter_staff"}
        for p in self.parties:
            p["phone_number"] = p.pop("phone")
            p["language_code"] = p.pop("language")
            p["created_at"] = p["updated_at"] = onboarded
        for r in self.relationships:
            r["created_at"] = ts(date.fromisoformat(r.pop("since_date")), 10, 0)
        for s in self.scales:
            s["label"] = s.pop("name")
            s["created_at"] = onboarded
        scale_owner = {s["id"]: s["jeweller_id"] for s in self.scales}
        for c in self.scale_checks:
            c["check_weight_mg"] = c.pop("reference_mg")
            c["checked_by"] = staff_of[scale_owner[c["scale_id"]]]
        for j in self.jobs:
            j["design_description"] = j.pop("design")
            j["design_category"] = j.pop("category")
            j["status"] = j.pop("job_status")
            j["created_at"] = j["issue"]["captured_at"] or ts(self.as_of - timedelta(days=1), 11, 0)
            j["updated_at"] = j["created_at"]
            for m in j["milestones"]:
                m.pop("days", None)
                m["milestone_name"] = m.pop("name")
                m["estimated_minutes"] = m.pop("hours") * 60
                # done_at is 18:00 IST, so the UTC date is the same calendar day
                m["actual_date"] = m["done_at"][:10] if m["done_at"] else None
                m["created_at"] = j["created_at"]
                m["updated_at"] = m["done_at"] or j["created_at"]

    def result(self) -> dict[str, Any]:
        self.contract_names()
        jobs = sorted(self.jobs, key=lambda j: j["job_ref"])
        return {
            "meta": {"generator": "seed.generate", "version": 2, "seed": self.seed, "as_of": self.as_of.isoformat(),
                     "golden_job_ref": GOLDEN_REF,
                     "note": "Demo data. Phones, GSTINs, HUIDs and gold rates are fake. Fine gold is computed by "
                             "packages/finegold, never stored here. Load ledger history with python -m seed.load_via_api."},
            "parties": self.parties, "relationships": self.relationships, "scales": self.scales,
            "scale_checks": self.scale_checks, "jobs": jobs, "lots": self.lots,
        }


def generate(seed: int = SEED_DEFAULT, as_of: date = AS_OF_DEFAULT) -> dict[str, Any]:
    g = _Gen(seed, as_of)
    g.build_cast()
    g.build_jobs()
    g.build_lots()
    return g.result()


def to_json(data: dict[str, Any]) -> str:
    return json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def main(argv: list[str] | None = None) -> None:
    from .sql import to_sql

    ap = argparse.ArgumentParser(description="Generate SonaSetu demo data")
    ap.add_argument("--seed", type=int, default=SEED_DEFAULT)
    ap.add_argument("--as-of", type=date.fromisoformat, default=AS_OF_DEFAULT)
    ap.add_argument("--out", type=Path, default=Path(__file__).with_name("out"))
    a = ap.parse_args(argv)
    data = generate(a.seed, a.as_of)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "seed.json").write_text(to_json(data), encoding="utf-8")
    (a.out / "seed.sql").write_text(to_sql(data), encoding="utf-8")
    print(f"wrote {a.out / 'seed.json'} and {a.out / 'seed.sql'}: "
          f"{len(data['parties'])} parties, {len(data['jobs'])} jobs, {len(data['lots'])} lots")


if __name__ == "__main__":
    main()
