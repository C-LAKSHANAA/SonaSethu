"""trust_profile: dual-signed facts only, mutual, every number explained."""
from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from .. import ProfileEvent, trust_profile


def closed(i, cat="necklace", due="2026-11-10", delivered="2026-11-09", within=True, signed=True):
    return ProfileEvent("JOB_CLOSED", f"j{i}", signed, {"design_category": cat, "due_date": due, "delivered_on": delivered,
                                                       "within_allowance": within})


def pay(i, days, method="UPI", signed=True):
    return ProfileEvent("PAYMENT", f"j{i}", signed, {"method": method, "days_to_payment": days})


def settle(i, same_day=True, honoured=True, signed=True):
    return ProfileEvent("SETTLEMENT", f"j{i}", signed, {"same_day": same_day, "wastage_honoured": honoured})


def test_karigar_profile_components():
    ev = [closed(1), closed(2, "bangle"), closed(3, delivered="2026-11-12"), closed(4, within=False),
          pay(1, 1), pay(2, 2, "CASH"), ProfileEvent("DISPUTE", "j4", True, {"resolved": True, "outcome": "settled by re-weighing together"})]
    p = trust_profile("karigar", ev)
    c = {x.key: x for x in p.components}
    assert list(c) == ["jobs_completed", "on_time_rate", "within_loss", "disputes", "digital_payments"]
    assert c["jobs_completed"].value_text == "4 jobs" and "3 necklaces, 1 bangles" in c["jobs_completed"].reasons[0]
    assert c["on_time_rate"].value_text == "75%" and c["on_time_rate"].reasons == ("3 of 4 delivered by the agreed due date.",)
    assert c["within_loss"].value_text == "75%"
    assert c["disputes"].value_text == "1 (settled)" and "re-weighing" in c["disputes"].reasons[0]
    assert c["digital_payments"].value_text == "1 UPI payment"


def test_only_dual_signed_events_count():
    p = trust_profile("karigar", [closed(1), closed(2, signed=False), closed(3, signed=False)])
    c = {x.key: x for x in p.components}
    assert c["jobs_completed"].value_text == "1 job"
    assert "2 records signed by one side only were left out." in p.reasons


def test_jeweller_profile_is_the_mirror():
    ev = [closed(i) for i in range(4)] + [pay(0, 1), pay(1, 2), pay(2, 1), pay(3, 9)] + \
         [settle(0), settle(1), settle(2, same_day=False), settle(3, honoured=False)] + \
         [ProfileEvent("DISPUTE", "j3", True, {"resolved": False})]
    p = trust_profile("jeweller_owner", ev)
    c = {x.key: x for x in p.components}
    assert {"days_to_payment", "settlement_speed", "wastage_honoured", "dispute_rate"} <= set(c)
    assert c["days_to_payment"].value_text == "1.5 days" and "slowest 9" in c["days_to_payment"].reasons[0]
    assert c["settlement_speed"].value_text == "Same day: 75%"
    assert c["wastage_honoured"].value_text == "75%" and "3 of 4" in c["wastage_honoured"].reasons[0]
    assert c["dispute_rate"].value_text == "25%"


def test_empty_profiles_say_so_with_a_number():
    for role in ("karigar", "jeweller_owner"):
        p = trust_profile(role, [])
        assert p.components and all(any(ch.isdigit() for ch in r) for c in p.components for r in c.reasons)


def test_other_roles_have_no_profile():
    with pytest.raises(ValueError):
        trust_profile("counter_staff", [])


def test_to_dict_matches_openapi():
    d = trust_profile("karigar", [closed(1)]).to_dict("p1")
    assert set(d) == {"party_id", "role", "components", "reasons"}
    assert set(d["components"][0]) == {"key", "value_text", "reasons"}


events = st.lists(st.builds(
    lambda kind, signed, i, b, days: {
        "JOB_CLOSED": closed(i, within=b, signed=signed, delivered="2026-11-09" if b else "2026-11-20"),
        "PAYMENT": pay(i, days, "UPI" if b else "CASH", signed),
        "SETTLEMENT": settle(i, b, not b, signed),
        "DISPUTE": ProfileEvent("DISPUTE", f"j{i}", signed, {"resolved": b}),
    }[kind],
    st.sampled_from(["JOB_CLOSED", "PAYMENT", "SETTLEMENT", "DISPUTE"]), st.booleans(), st.integers(0, 50),
    st.booleans(), st.integers(0, 30)), max_size=60)


@given(events, st.sampled_from(["karigar", "jeweller_owner"]))
def test_unsigned_events_never_change_the_components(ev, role):
    signed_only = [e for e in ev if e.dual_signed]
    assert trust_profile(role, ev).components == trust_profile(role, signed_only).components
    for c in trust_profile(role, ev).components:
        for r in c.reasons:
            assert r.endswith(".") and any(ch.isdigit() for ch in r)
