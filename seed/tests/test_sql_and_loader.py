"""SQL output and API loader tests. The loader is exercised with a fake transport, no server needed."""
import pytest

from seed.generate import generate
from seed.load_via_api import AGENT, FakeTransport, build_plan, execute
from seed.sql import sql_literal, to_sql


@pytest.fixture(scope="module")
def data():
    return generate()


def test_sql_is_deterministic_and_transactional(data):
    a, b = to_sql(data), to_sql(data)
    assert a == b
    assert a.startswith("-- SonaSetu seed") and "BEGIN;" in a and a.rstrip().endswith("COMMIT;")


def test_sql_contains_reference_data_and_j1042(data):
    s = to_sql(data)
    for table in ("parties", "relationships", "scales", "scale_checks", "jobs", "milestones"):
        assert f"INSERT INTO {table} " in s, table
    assert "'J-1042'" in s


def test_sql_leaves_ledger_tables_to_the_api_or_finegold(data):
    s = to_sql(data)
    assert "INSERT INTO ledger_entries" not in s
    assert "load_via_api" in s  # the header says how ledger rows are created


def test_sql_literal_escaping():
    assert sql_literal("D'Souza") == "'D''Souza'"
    assert sql_literal(None) == "NULL"
    assert sql_literal(5) == "5"
    assert sql_literal(True) == "TRUE"
    with pytest.raises(TypeError):
        sql_literal(1.5)  # never a float


def test_plan_order_and_human_gate(data):
    plan = build_plan(data)
    seen = set()
    for i, call in enumerate(plan):
        # the agent token is used only to draft (and to read); never to sign, confirm or pay
        if call.actor == AGENT:
            assert call.method == "GET" or call.path.endswith("/draft") or call.path.endswith("/remind"), call
        for dep in call.after:
            assert dep in seen, f"{call.key} runs before {dep}"
        seen.add(call.key)


def test_both_sides_capture_and_sign_every_issue(data):
    plan = build_plan(data)
    for j in data["jobs"]:
        if j["job_status"] == "OPEN":
            continue
        ref = j["job_ref"]
        caps = [c for c in plan if c.path == "/captures" and c.key.startswith(f"{ref}:issue:capture")]
        sides = {c.side for c in caps}
        assert sides == {"jeweller", "karigar"}, ref
        att = [c for c in plan if c.path == "/attestations" and c.key.startswith(f"{ref}:issue:attest")]
        assert {c.side for c in att} == {"jeweller", "karigar"}, ref


def test_j1042_stops_at_a_proposed_settlement(data):
    plan = build_plan(data)
    keys = [c.key for c in plan if c.key.startswith("J-1042:")]
    assert "J-1042:settlement:draft" in keys
    assert not any("settlement:attest" in k or "payment" in k for k in keys)


def test_execute_resolves_ids_from_responses(data):
    plan = build_plan(data)
    t = FakeTransport()
    results = execute(plan, t)
    assert results["ok"] == len(plan) and results["failed"] == 0
    # a capture for the second side of J-1042 reused the entry id created by the first
    issue = [c for c in t.calls if c["key"].startswith("J-1042:issue:capture")]
    assert len(issue) >= 2
    assert issue[0]["body"].get("entry_id") is None  # first reading opens the entry
    assert {c["body"]["entry_id"] for c in issue[1:]} == {t.ids["J-1042:issue:capture:r1:jeweller"]}
    # no helper fields leak into real request bodies
    assert all("job_ref_hint" not in c["body"] for c in t.calls)


def test_execute_stops_on_first_failure_and_reports_it(data):
    plan = build_plan(data)
    t = FakeTransport(fail_on=plan[5].key)
    results = execute(plan, t)
    assert results["failed"] == 1 and results["ok"] == 5
    assert plan[5].key in results["error"]
