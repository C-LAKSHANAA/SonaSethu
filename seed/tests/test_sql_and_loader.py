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


def test_sql_contains_base_rows_only(data):
    s = to_sql(data)
    for table in ("parties", "relationships", "scales"):
        assert f"INSERT INTO {table} " in s, table
    for table in ("scale_checks", "jobs", "milestones"):  # created through the API, never twice
        assert f"INSERT INTO {table} " not in s, table
    assert "'+919000000003'" in s  # Manjunath can log in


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
        if j["status"] == "OPEN":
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
    # the entry is opened once, and both sides' readings go to that same entry
    assert {c["body"]["entry_id"] for c in issue} == {t.ids["J-1042:issue:open"]}
    assert {c["actor"] for c in issue} == {next(p["id"] for p in data["parties"] if p["phone_number"] == "+919000000002"),
                                         next(p["id"] for p in data["parties"] if p["phone_number"] == "+919000000003")}
    # no helper fields leak into real request bodies
    assert all("job_ref_hint" not in c["body"] for c in t.calls)


def test_execute_stops_on_first_failure_and_reports_it(data):
    plan = build_plan(data)
    t = FakeTransport(fail_on=plan[5].key)
    results = execute(plan, t)
    assert results["failed"] == 1 and results["ok"] == 5
    assert plan[5].key in results["error"]


def test_open_job_is_only_created(data):
    plan = build_plan(data)
    assert [c.key for c in plan if c.key.startswith("J-1043:")] == ["J-1043:job:create"]


def test_mismatch_round_reuses_the_entry_and_is_followed_by_a_reweigh(data):
    plan = build_plan(data)
    for j in data["jobs"]:
        rounds = j["issue"]["capture_rounds"]
        if len(rounds) < 2:
            continue
        ref = j["job_ref"]
        opens = [c for c in plan if c.key == f"{ref}:issue:open"]
        caps = [c for c in plan if c.key.startswith(f"{ref}:issue:capture")]
        assert len(opens) == 1 and len(caps) == 2 * len(rounds)
        assert rounds[0]["jeweller_value_mg"] != rounds[0]["karigar_value_mg"]
        assert rounds[-1]["jeweller_value_mg"] == rounds[-1]["karigar_value_mg"]


def test_karigar_side_never_sends_the_jeweller_scale(data):
    for c in build_plan(data):
        if c.path == "/captures":
            assert ("scale_id" in c.body) == (c.side == "jeweller"), c.key
