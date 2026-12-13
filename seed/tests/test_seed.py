"""Seed data contract tests (person D, Task 1). Run from the repo root: python -m pytest seed"""
import json
import re
import uuid
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

import pytest
from hypothesis import HealthCheck, given, settings, strategies as st

from seed.generate import AS_OF_DEFAULT, SEED_DEFAULT, generate, to_json
from seed.prior import load_prior, lookup

ENUMS = {
    "role": {"jeweller_owner", "counter_staff", "karigar", "karigar_helper", "refiner", "customer", "agent"},
    "job_status": {"OPEN", "ISSUED", "IN_PROGRESS", "RETURNED", "SETTLING", "CLOSED", "DISPUTED"},
    "settlement_status": {"PROPOSED", "SIGNED_ONE", "SIGNED_BOTH", "DISPUTED", "CLOSED"},
    "settlement_option": {"KARIGAR_RETURNS_METAL", "DEDUCT_AT_RATE", "HOLD_FOR_REFINER", "CARRY_FORWARD"},
    "capture_source": {"PHOTO_OCR", "VOICE", "TYPED", "SCALE_DEVICE"},
    "language": {"en-IN", "hi-IN", "kn-IN", "ta-IN", "te-IN", "bn-IN"},
}
GOLDEN = {
    "job_ref": "J-1042",
    "issue_gross_mg": 100000,
    "issue_purity_ppt": 916,
    "piece_gross_mg": 95200,
    "piece_purity_ppt": 916,
    "scrap_gross_mg": 1500,
    "scrap_purity_ppt": 916,
    "allowed_wastage_bp": 300,
}
UNIT_SUFFIXES = ("_mg", "_ppt", "_bp", "_paise", "_paise_per_g")
TS = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SNAKE = re.compile(r"^_?[a-z][a-z0-9_]*$")


@pytest.fixture(scope="module")
def data():
    return generate()


def walk(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield path + "." + k, k, v
            yield from walk(v, path + "." + k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk(v, f"{path}[{i}]")


def parties(data, role):
    return [p for p in data["parties"] if p["role"] == role]


def job(data, ref):
    return next(j for j in data["jobs"] if j["job_ref"] == ref)


# ---------------- shape and contract ----------------

def test_counts(data):
    assert len(parties(data, "jeweller_owner")) == 3
    assert len(parties(data, "karigar")) == 6
    assert len(data["jobs"]) == 40


def test_every_unit_field_is_an_integer(data):
    for path, key, value in walk(data):
        if key.endswith(UNIT_SUFFIXES) and value is not None:
            assert isinstance(value, int) and not isinstance(value, bool), f"{path} = {value!r} is not an integer"


def test_ids_are_uuid_v4(data):
    for path, key, value in walk(data):
        if (key == "id" or key.endswith("_id")) and value is not None:
            assert uuid.UUID(value).version == 4, path
        if key.endswith("_ids"):
            for v in value:
                assert uuid.UUID(v).version == 4, path


def test_timestamps_and_dates(data):
    for path, key, value in walk(data):
        if key.endswith("_at") and value is not None:
            assert TS.match(value), f"{path} = {value}"
        if (key.endswith("_date") or key.endswith("_on")) and value is not None:
            assert DAY.match(value), f"{path} = {value}"


def test_keys_are_snake_case(data):
    for path, key, _ in walk(data):
        assert SNAKE.match(key), path


def test_enums(data):
    for p in data["parties"]:
        assert p["role"] in ENUMS["role"]
        if p.get("language_code"):
            assert p["language_code"] in ENUMS["language"]
    for j in data["jobs"]:
        assert j["status"] in ENUMS["job_status"]
        for r in j["issue"]["capture_rounds"]:
            assert r["jeweller_source"] in ENUMS["capture_source"] and r["karigar_source"] in ENUMS["capture_source"]
        s = j["settlement"]
        if s:
            assert s["settlement_status"] in ENUMS["settlement_status"]
            assert s["option"] is None or s["option"] in ENUMS["settlement_option"]


def test_references_resolve(data):
    ids = {p["id"]: p for p in data["parties"]}
    scales = {s["id"]: s for s in data["scales"]}
    jobs = {j["id"]: j for j in data["jobs"]}
    rel = {(r["jeweller_id"], r["karigar_id"]) for r in data["relationships"]}
    for j in data["jobs"]:
        assert ids[j["jeweller_id"]]["role"] == "jeweller_owner"
        assert ids[j["karigar_id"]]["role"] == "karigar"
        assert (j["jeweller_id"], j["karigar_id"]) in rel, j["job_ref"]
        assert scales[j["issue"]["scale_id"]]["jeweller_id"] == j["jeweller_id"]
    for s in data["parties"]:
        if s["role"] == "counter_staff":
            assert ids[s["jeweller_id"]]["role"] == "jeweller_owner"
    for lot in data["lots"]:
        assert ids[lot["refiner_id"]]["role"] == "refiner"
        for jid in lot["job_ids"]:
            assert jobs[jid]["jeweller_id"] == lot["jeweller_id"]


def test_job_refs_unique_and_formatted(data):
    refs = [j["job_ref"] for j in data["jobs"]]
    assert len(refs) == len(set(refs))
    assert all(re.match(r"^J-\d{4}$", r) for r in refs)


# ---------------- golden J-1042 ----------------

def test_golden_j1042_inputs_exact(data):
    j = job(data, "J-1042")
    assert j["issue"]["gross_mg"] == GOLDEN["issue_gross_mg"]
    assert j["issue"]["purity_ppt"] == GOLDEN["issue_purity_ppt"]
    assert j["issue"]["stone_mg"] == 0
    assert j["return"]["piece_gross_mg"] == GOLDEN["piece_gross_mg"]
    assert j["return"]["piece_purity_ppt"] == GOLDEN["piece_purity_ppt"]
    assert j["return"]["stone_mg"] == 0
    assert j["return"]["scrap_gross_mg"] == GOLDEN["scrap_gross_mg"]
    assert j["return"]["scrap_purity_ppt"] == GOLDEN["scrap_purity_ppt"]
    assert j["return"]["pending_recoverable_mg"] == 0
    assert j["terms"]["allowed_wastage_bp"] == GOLDEN["allowed_wastage_bp"]
    assert j["design_category"] == "necklace" and j["technique"] == "handmade"
    assert j["status"] == "SETTLING"
    assert j["settlement"]["settlement_status"] == "PROPOSED" and j["settlement"]["signatures"] == []


def test_golden_fine_numbers_via_finegold_when_available(data):
    """Fine gold is computed only in packages/finegold (person A). Skip where it is not importable."""
    finegold = pytest.importorskip("finegold")
    j = job(data, "J-1042")
    fine = finegold.calculate_fine_gold
    issued = fine(j["issue"]["gross_mg"], j["issue"]["purity_ppt"])
    piece = fine(j["return"]["piece_gross_mg"], j["return"]["piece_purity_ppt"])
    scrap = fine(j["return"]["scrap_gross_mg"], j["return"]["scrap_purity_ppt"])
    assert (issued, piece, scrap) == (91600, 87203, 1374)
    assert issued - piece - scrap == 3023
    assert finegold.calculate_loss_bp(issued, piece + scrap) == 330


def test_golden_shop_prior_row():
    prior = load_prior()
    row = lookup(prior, "necklace", "handmade", 100000, 916)
    assert (row["mean_bp"], row["sd_bp"]) == (250, 60)
    # 330 bp sits above mean + 1 sd (310) and below the 95th percentile (~349): BORDERLINE in Task 2
    assert row["mean_bp"] + row["sd_bp"] < 330 < row["mean_bp"] + 1.645 * row["sd_bp"]


# ---------------- scenario requirements ----------------

def test_one_karigar_works_for_all_three_jewellers(data):
    by_karigar = defaultdict(set)
    for r in data["relationships"]:
        by_karigar[r["karigar_id"]].add(r["jeweller_id"])
    multi = [k for k, js in by_karigar.items() if len(js) == 3]
    assert len(multi) == 1
    # and he actually has jobs with all three
    jobs_by = {j["jeweller_id"] for j in data["jobs"] if j["karigar_id"] == multi[0]}
    assert len(jobs_by) == 3


def weekly_demand(data, karigar_id, week_start):
    end = week_start + timedelta(days=7)
    hours, jewellers = 0, set()
    for j in data["jobs"]:
        if j["karigar_id"] != karigar_id:
            continue
        for m in j["milestones"]:
            d = date.fromisoformat(m["planned_date"])
            if m["status"] != "DONE" and week_start <= d < end:
                hours += m["estimated_minutes"] // 60
                jewellers.add(j["jeweller_id"])
    return hours, jewellers


def test_multi_jeweller_karigar_is_overloaded_in_a_coming_week(data):
    by_karigar = defaultdict(set)
    for r in data["relationships"]:
        by_karigar[r["karigar_id"]].add(r["jeweller_id"])
    kid = next(k for k, js in by_karigar.items() if len(js) == 3)
    cap = next(p for p in data["parties"] if p["id"] == kid)["capacity_hours_per_week"]
    as_of = date.fromisoformat(data["meta"]["as_of"])
    weeks = [as_of + timedelta(days=7 * i) for i in range(0, 4)]
    over = [(w, *weekly_demand(data, kid, w)) for w in weeks]
    overloaded = [w for w, h, js in over if h > cap]
    assert len(overloaded) >= 1, over
    # the overloaded week mixes work from all three jewellers (what only he can see)
    assert any(len(js) == 3 for w, h, js in over if h > cap)
    # the overload is real but plausible: not more than about 1.5x his own week
    assert all(h <= cap * 3 // 2 for w, h, js in over), over
    # this week he is busy but within capacity; next week is over (what only he can see)
    assert over[0][1] <= cap < over[1][1], over
    # other karigars are not overloaded in the first coming week
    for k in by_karigar:
        if k != kid:
            cap_k = next(p for p in data["parties"] if p["id"] == k)["capacity_hours_per_week"]
            assert weekly_demand(data, k, weeks[0])[0] <= cap_k


def test_status_mix_covers_every_screen(data):
    c = Counter(j["status"] for j in data["jobs"])
    assert c["CLOSED"] >= 20  # history for FairLoss and Sona Patra
    for s in ("OPEN", "ISSUED", "IN_PROGRESS", "RETURNED", "SETTLING"):
        assert c[s] >= 1, s


def test_categories_spread_and_in_prior(data):
    prior = load_prior()
    cats = Counter(j["design_category"] for j in data["jobs"])
    assert len(cats) >= 5
    for j in data["jobs"]:
        assert lookup(prior, j["design_category"], j["technique"], j["issue"]["gross_mg"], j["issue"]["purity_ppt"]) is not None


def test_losses_are_realistic_and_never_on_the_allowance_edge(data):
    prior = load_prior()
    for j in data["jobs"]:
        if not j["return"]:
            continue
        g = j["_generator"]
        row = lookup(prior, j["design_category"], j["technique"], j["issue"]["gross_mg"], j["issue"]["purity_ppt"])
        assert row["mean_bp"] - 3 * row["sd_bp"] <= g["target_loss_bp"] <= row["mean_bp"] + 4 * row["sd_bp"], j["job_ref"]
        if j["job_ref"] != "J-1042":
            # keeps "is there an excess?" unambiguous whatever rounding finegold applies
            assert abs(g["target_loss_bp"] - j["terms"]["allowed_wastage_bp"]) >= 5, j["job_ref"]


def test_returned_weights_are_physically_possible(data):
    for j in data["jobs"]:
        r = j["return"]
        if not r:
            continue
        i = j["issue"]
        assert 0 < r["piece_gross_mg"] < i["gross_mg"] + r["stone_mg"] - i["stone_mg"] + 1
        assert r["scrap_gross_mg"] >= 0 and r["pending_recoverable_mg"] >= 0
        assert r["stone_count"] == i["stone_count"] and r["stone_mg"] == i["stone_mg"]


def test_upward_drift_pair_exists_for_cusum(data):
    """Three or more consecutive closed jobs for one karigar-jeweller pair with rising loss."""
    pairs = defaultdict(list)
    for j in data["jobs"]:
        if j["status"] == "CLOSED":
            pairs[(j["jeweller_id"], j["karigar_id"])].append(j)
    found = False
    for jobs in pairs.values():
        jobs.sort(key=lambda x: x["return"]["returned_at"])
        z = [x["_generator"]["target_loss_z"] for x in jobs]
        for a in range(len(z) - 2):
            if z[a] < z[a + 1] < z[a + 2] and z[a + 2] >= 1.5:
                found = True
    assert found


def test_capture_rounds_include_mismatches_then_matches(data):
    mismatched = [j for j in data["jobs"] if len(j["issue"]["capture_rounds"]) > 1]
    assert 1 <= len(mismatched) <= 5
    for j in data["jobs"]:
        rounds = j["issue"]["capture_rounds"]
        if not rounds:
            assert j["status"] == "OPEN", j["job_ref"]  # nothing weighed yet
            continue
        last = rounds[-1]
        if j["status"] != "OPEN":
            assert last["jeweller_value_mg"] == last["karigar_value_mg"] == j["issue"]["gross_mg"]
        for r in rounds[:-1]:
            assert r["jeweller_value_mg"] != r["karigar_value_mg"]


def test_closed_jobs_are_signed_by_both_and_paid(data):
    for j in data["jobs"]:
        if j["status"] != "CLOSED":
            continue
        s = j["settlement"]
        assert s["settlement_status"] == "CLOSED"
        assert {x["side"] for x in s["signatures"]} == {"jeweller", "karigar"}
        assert j["payment"]["paid_at"] >= j["return"]["returned_at"]
        assert j["payment"]["delay_days"] >= 0
        assert re.match(r"^[A-Z0-9]{6}$", j["return"]["huid"])


def test_payment_delays_differ_by_jeweller(data):
    """Jeweller profiles need visibly different days-to-payment."""
    owners = {p["id"]: p["name"] for p in parties(data, "jeweller_owner")}
    delays = defaultdict(list)
    for j in data["jobs"]:
        if j["payment"] and j["payment"]["paid_at"]:
            delays[owners[j["jeweller_id"]]].append(j["payment"]["delay_days"])
    med = {k: sorted(v)[len(v) // 2] for k, v in delays.items()}
    assert med["Ravi Jewellers"] < med["Sri Lakshmi Gold"]


def test_lots_and_a_dispute_exist(data):
    assert len(data["lots"]) >= 2
    assert any(l["assay"] for l in data["lots"]) and any(not l["assay"] for l in data["lots"])
    assert any(j["dispute"] for j in data["jobs"])


def test_demo_logins_match_the_web_fixtures(data):
    phones = {p["phone_number"]: (p["role"], p["name"]) for p in data["parties"] if p.get("phone_number")}
    assert phones["+919000000001"][0] == "jeweller_owner"
    assert phones["+919000000002"][0] == "counter_staff"
    assert phones["+919000000003"] == ("karigar", "Manjunath K.")
    assert len(phones) == len([p for p in data["parties"] if p.get("phone_number")])  # unique


def test_no_personal_or_secret_looking_data(data):
    text = to_json(data)
    for p in data["parties"]:
        if p.get("phone_number"):
            assert p["phone_number"].startswith("+91900000"), "demo phones only"
        if p.get("gstin"):
            assert p["gstin"].endswith("DEMO") or "DEMO" in p.get("gstin_note", "")
    assert "password" not in text.lower() and "secret" not in text.lower()


# ---------------- determinism ----------------

def test_same_seed_same_bytes():
    assert to_json(generate()) == to_json(generate())


def test_as_of_moves_dates_but_not_ids():
    a = generate(as_of=AS_OF_DEFAULT)
    b = generate(as_of=AS_OF_DEFAULT + timedelta(days=30))
    assert [j["id"] for j in a["jobs"]] == [j["id"] for j in b["jobs"]]
    assert job(a, "J-1042")["issue"] == {**job(b, "J-1042")["issue"], "captured_at": job(a, "J-1042")["issue"]["captured_at"],
                                         "capture_rounds": job(a, "J-1042")["issue"]["capture_rounds"]}


@settings(max_examples=15, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(st.integers(min_value=0, max_value=2**31))
def test_invariants_hold_for_any_seed(seed):
    d = generate(seed=seed)
    assert len(d["jobs"]) == 40
    j = job(d, "J-1042")
    assert (j["issue"]["gross_mg"], j["return"]["piece_gross_mg"], j["return"]["scrap_gross_mg"]) == (100000, 95200, 1500)
    for path, key, value in walk(d):
        if key.endswith(UNIT_SUFFIXES) and value is not None:
            assert isinstance(value, int), path
    kid = next(p["id"] for p in d["parties"] if p["name"] == "Manjunath K.")
    as_of = date.fromisoformat(d["meta"]["as_of"])
    assert weekly_demand(d, kid, as_of + timedelta(days=7))[0] > 48  # the overloaded coming week, for any seed


def test_committed_output_matches_the_generator():
    """seed/out is committed for people without Python (mock server, agents); it must never drift."""
    from pathlib import Path

    from seed.sql import to_sql

    out = Path(__file__).resolve().parents[1] / "out"
    d = generate()
    assert (out / "seed.json").read_text(encoding="utf-8") == to_json(d), "run: python -m seed.generate"
    assert (out / "seed.sql").read_text(encoding="utf-8") == to_sql(d), "run: python -m seed.generate"
