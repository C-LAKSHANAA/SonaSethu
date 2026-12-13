"""seed.json -> seed.sql (reference data only).

Ledger history (entries, captures, attestations, settlements, payments, lots, assays, disputes)
is NOT written as SQL: those rows carry hashes from packages/finegold (person A) and must pass the
ledger's own rules. Create them with `python -m seed.load_via_api`, which also exercises
Do-Kaanta and row-level security.

ASSUMED table and column names, pending contracts/schema.sql from person A. When it lands, only
TABLES below should need to change.
"""
from __future__ import annotations

import json
from typing import Any, Callable

Row = dict[str, Any]


def sql_literal(v: Any) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        raise TypeError("floats are never written for gold, money or percentages")
    if isinstance(v, (dict, list)):
        return sql_literal(json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=False)) + "::jsonb"
    if isinstance(v, str):
        return "'" + v.replace("'", "''") + "'"
    raise TypeError(f"cannot write {type(v).__name__} to SQL")


def _parties(d: Row) -> list[Row]:
    cols = ("id", "role", "name", "phone", "language", "jeweller_id", "karigar_id", "gstin", "capacity_hours_per_week")
    # owners first so that staff and helpers can reference them
    order = {"jeweller_owner": 0, "karigar": 1, "refiner": 2, "customer": 3, "counter_staff": 4, "karigar_helper": 5}
    return [{c: p.get(c) for c in cols} for p in sorted(d["parties"], key=lambda p: (order[p["role"]], p["id"]))]


def _jobs(d: Row) -> list[Row]:
    return [{
        "id": j["id"], "job_ref": j["job_ref"], "jeweller_id": j["jeweller_id"], "karigar_id": j["karigar_id"],
        "customer_id": j["customer_id"], "design": j["design"], "category": j["category"], "technique": j["technique"],
        "occasion_date": j["occasion_date"], "due_date": j["due_date"], "job_status": j["job_status"],
        "allowed_wastage_bp": j["terms"]["allowed_wastage_bp"], "labour_rate_paise_per_g": j["terms"]["labour_rate_paise_per_g"],
    } for j in d["jobs"]]


def _milestones(d: Row) -> list[Row]:
    return [{"id": m["id"], "job_id": j["id"], "seq": m["seq"], "name": m["name"], "hours": m["hours"],
             "planned_date": m["planned_date"], "status": m["status"], "done_at": m["done_at"]}
            for j in d["jobs"] for m in j["milestones"]]


TABLES: list[tuple[str, Callable[[Row], list[Row]]]] = [
    ("parties", _parties),
    ("relationships", lambda d: [{k: r[k] for k in ("id", "jeweller_id", "karigar_id", "since_date")} for r in d["relationships"]]),
    ("scales", lambda d: [{k: s[k] for k in ("id", "jeweller_id", "name", "resolution_mg", "last_verified_on")} for s in d["scales"]]),
    ("scale_checks", lambda d: [{k: c[k] for k in ("id", "scale_id", "reference_mg", "reading_mg", "checked_at")} for c in d["scale_checks"]]),
    ("jobs", _jobs),
    ("milestones", _milestones),
]


def to_sql(d: Row) -> str:
    out = [
        f"-- SonaSetu seed (generator {d['meta']['generator']} v{d['meta']['version']}, seed {d['meta']['seed']}, as of {d['meta']['as_of']})",
        "-- Reference data only. Ledger history is created through the API: python -m seed.load_via_api",
        "-- Table and column names are ASSUMED until contracts/schema.sql (person A) exists.",
        "-- Demo data: phones, GSTINs, HUIDs and gold rates are fake.",
        "BEGIN;",
    ]
    for table, rows_of in TABLES:
        rows = rows_of(d)
        if not rows:
            continue
        cols = list(rows[0].keys())
        out.append(f"\n-- {table}: {len(rows)} rows")
        for r in rows:
            out.append(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(sql_literal(r[c]) for c in cols)});")
    out.append("\nCOMMIT;")
    return "\n".join(out) + "\n"
