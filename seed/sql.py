"""seed.json -> seed.sql: the rows the API cannot create (parties, relationships, scales).

Columns follow contracts/schema.sql (person A); seed/tests/test_contract_conformance.py checks it.
Everything else (scale checks, jobs, entries, captures, attestations, milestones, settlements,
payments, lots, assays, disputes) is created through the API by `python -m seed.load_via_api`, so
nothing is loaded twice and every ledger row passes Do-Kaanta, both signatures and row-level security.

Fields with no column yet (capacity_hours_per_week, staff -> jeweller, helper -> karigar, gstin) stay
in seed.json; seed/contract_gaps.py lists them and docs/contract-requests/D-001.md asks A for them.
"""
from __future__ import annotations

import json
from typing import Any

Row = dict[str, Any]

PARTY_COLUMNS = ("id", "role", "phone_number", "name", "language_code", "created_at", "updated_at")
RELATIONSHIP_COLUMNS = ("id", "jeweller_id", "karigar_id", "created_at")
SCALE_COLUMNS = ("id", "jeweller_id", "label", "resolution_mg", "last_verified_on", "created_at")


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


def rows(d: Row) -> list[tuple[str, list[Row]]]:
    """(table, rows) in insert order: parties before anything that references them."""
    order = {"jeweller_owner": 0, "counter_staff": 1, "karigar": 2, "karigar_helper": 3, "refiner": 4, "customer": 5}
    parties = sorted(d["parties"], key=lambda p: (order[p["role"]], p["id"]))
    return [
        ("parties", [{c: p[c] for c in PARTY_COLUMNS} for p in parties]),
        ("relationships", [{c: r[c] for c in RELATIONSHIP_COLUMNS} for r in d["relationships"]]),
        ("scales", [{c: s[c] for c in SCALE_COLUMNS} for s in d["scales"]]),
    ]


def to_sql(d: Row) -> str:
    out = [
        f"-- SonaSetu seed (generator {d['meta']['generator']} v{d['meta']['version']}, seed {d['meta']['seed']}, as of {d['meta']['as_of']})",
        "-- Rows the API cannot create: parties, relationships, scales. Columns follow contracts/schema.sql.",
        "-- Everything else is created through the API: python -m seed.load_via_api",
        "-- Demo data: phones, GSTINs, HUIDs and gold rates are fake.",
        "BEGIN;",
    ]
    for table, rs in rows(d):
        if not rs:
            continue
        cols = list(rs[0].keys())
        out.append(f"\n-- {table}: {len(rs)} rows")
        for r in rs:
            out.append(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(sql_literal(r[c]) for c in cols)});")
    out.append("\nCOMMIT;")
    return "\n".join(out) + "\n"
