"""The seed speaks A's contract: every column, request field and response field it uses exists in
contracts/, except the ones listed in seed/contract_gaps.py, and each of those really is missing."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from seed.contract_gaps import BY_ID, GAPS
from seed.generate import generate
from seed.load_via_api import AGENT, auth_bodies, build_plan, main
from seed.sql import rows

from . import contract as C

pytestmark = pytest.mark.skipif(not (C.SCHEMA.exists() and C.OPENAPI.exists()), reason="contracts/ not present")
REQUEST_DIR = Path(__file__).resolve().parents[2] / "docs" / "contract-requests"

# seed.json keys that are not table columns on purpose (kept for the generator, the loader or C's fixtures)
SEED_ONLY = {
    "parties": {"gstin_note"},  # says the GSTIN is fake
    "jobs": {"helper_id", "terms", "issue", "return", "milestones", "settlement", "payment", "dispute", "_generator"},
    "milestones": {"seq", "done_at"},
}


@pytest.fixture(scope="module")
def data():
    return generate()


@pytest.fixture(scope="module")
def plan(data):
    return build_plan(data)


def _gap_columns(table: str) -> set[str]:
    return {g.field for g in GAPS if g.kind == "column" and g.target == table}


# ----------------------------------------------------------------- every gap is real


@pytest.mark.parametrize("gap", GAPS, ids=lambda g: g.id)
def test_each_gap_is_really_missing_from_the_contract(gap):
    if gap.kind == "behaviour":
        assert C.operation(*gap.target.split(" ", 1)) is not None  # the endpoint exists; the behaviour is the ask
    elif gap.kind == "endpoint":
        assert C.operation(*gap.target.split(" ", 1)) is None, f"{gap.id} is closed: remove it"
    elif gap.kind == "request_field":
        assert gap.field not in C.request_schema(*gap.target.split(" ", 1))[0], f"{gap.id} is closed: remove it"
    elif gap.kind == "optional_field":
        assert gap.field in C.request_schema(*gap.target.split(" ", 1))[1], f"{gap.id} is closed: remove it"
    elif gap.kind == "response_field":
        assert not C.response_has(*gap.target.split(" ", 1), gap.field), f"{gap.id} is closed: remove it"
    elif gap.kind == "column":
        assert gap.target in C.schema() and gap.field not in C.schema()[gap.target], f"{gap.id} is closed: remove it"
    else:
        pytest.fail(f"unknown kind {gap.kind}")


def test_request_to_a_names_every_gap():
    text = "\n".join(p.read_text(encoding="utf-8") for p in sorted(REQUEST_DIR.glob("D-*.md")))
    for g in GAPS:
        assert re.search(rf"\b{g.id}\b", text), g.id


# ----------------------------------------------------------------- seed.sql against schema.sql


def test_sql_rows_fit_schema(data):
    sch = C.schema()
    for table, rs in rows(data):
        assert table in sch, table
        cols = sch[table]
        for r in rs:
            assert set(r) <= set(cols), (table, set(r) - set(cols))
            for name, spec in cols.items():
                if spec["required"]:
                    assert r.get(name) is not None, (table, name)
                if spec["enum"] and r.get(name) is not None:
                    assert r[name] in spec["enum"], (table, name, r[name])
                if spec["type"] == "INTEGER" and r.get(name) is not None:
                    assert type(r[name]) is int, (table, name)


def test_sql_writes_only_rows_the_api_cannot_create(data):
    # parties, relationships and scales have no POST endpoint; everything else goes through the API,
    # so nothing is loaded twice
    assert [t for t, _ in rows(data)] == ["parties", "relationships", "scales"]


# ----------------------------------------------------------------- seed.json uses contract names


def _check_names(obj: dict, table: str) -> None:
    allowed = set(C.schema()[table]) | _gap_columns(table) | SEED_ONLY.get(table, set())
    extra = set(obj) - allowed
    assert not extra, f"{table}: {sorted(extra)} are not in schema.sql, contract_gaps or SEED_ONLY"


def test_seed_json_uses_schema_column_names(data):
    for p in data["parties"]:
        _check_names(p, "parties")
    for r in data["relationships"]:
        _check_names(r, "relationships")
    for s in data["scales"]:
        _check_names(s, "scales")
    for c in data["scale_checks"]:
        _check_names(c, "scale_checks")
    for j in data["jobs"]:
        _check_names(j, "jobs")
        assert j["status"] in C.schema()["jobs"]["status"]["enum"]
        for m in j["milestones"]:
            _check_names(m, "milestones")
    roles = C.schema()["parties"]["role"]["enum"]
    assert all(p["role"] in roles for p in data["parties"])


def test_settlement_and_lot_values_fit_schema_enums(data):
    sch = C.schema()
    for j in data["jobs"]:
        s = j["settlement"]
        if s:
            assert s["settlement_status"] in sch["settlements"]["settlement_status"]["enum"]
            assert s["option"] is None or s["option"] in sch["settlements"]["settlement_option"]["enum"]


# ----------------------------------------------------------------- loader against openapi.yaml


def _gaps_for(call, kind):
    return {BY_ID[g].field for g in call.gaps if BY_ID[g].kind == kind}


def test_every_loader_call_matches_openapi_or_names_its_gap(plan):
    for call in plan:
        path = re.sub(r"\$\{[^}]+\}", "{id}", call.path)
        target = f"{call.method} {path}"
        for g in call.gaps:  # a gap is only tagged where it applies
            gap = BY_ID[g]
            assert gap.kind != "column", (call.key, g)
            if gap.kind != "behaviour":
                assert C.operation(*gap.target.split(" ", 1)) is None or \
                    re.sub(r"\{[^}]+\}", "{}", gap.target) == re.sub(r"\{[^}]+\}", "{}", target), (call.key, g)
        if any(BY_ID[g].kind == "endpoint" for g in call.gaps):
            continue
        assert C.operation(call.method, call.path) is not None, f"{call.key}: {target} is not in openapi.yaml"
        props, required = C.request_schema(call.method, call.path)
        body = set(call.body)
        assert body <= props | _gaps_for(call, "request_field"), (call.key, body - props)
        assert required - _gaps_for(call, "optional_field") <= body, (call.key, required - body)
        for name in body:
            enum = C.request_enum(call.method, call.path, name)
            value = call.body[name]
            if enum and value is not None:
                assert value in enum, (call.key, name, value)
        for field_name, _ in call.remember:
            assert field_name in C.response_properties(call.method, call.path) | _gaps_for(call, "response_field"), \
                (call.key, field_name)


def test_auth_bodies_match_openapi():
    req, ver = auth_bodies("+919000000001", "000000")
    props, required = C.request_schema("POST", "/auth/request-code")
    assert required <= set(req) <= props
    props, required = C.request_schema("POST", "/auth/verify")
    assert required <= set(ver) <= props
    assert "token" in C.response_properties("POST", "/auth/verify")


def test_agent_calls_exist_in_contract_and_only_draft(plan):
    for call in plan:
        if call.actor == AGENT:
            assert call.method == "POST" and call.path == "/milestones/draft"


def test_live_run_refuses_while_gaps_are_open(monkeypatch, capsys):
    monkeypatch.setenv("SEED_DEV_CODE", "x")
    monkeypatch.setenv("AGENT_TOKEN", "x")
    with pytest.raises(SystemExit) as e:
        main(["--base-url", "http://127.0.0.1:9"])  # nothing listens there; it must stop before any request
    assert "G01" in str(e.value) and "D-001" in str(e.value)
