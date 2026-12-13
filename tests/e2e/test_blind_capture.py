"""Do-Kaanta over HTTP (plan Task 6): two blind readings that differ, then a re-weigh that matches,
then both sign and the entry locks. Neither side sees the other's number before sending its own."""
from __future__ import annotations

from .conftest import headers

NEEDED = ("POST /jobs", "POST /entries", "POST /captures", "GET /entries/{id}", "POST /attestations")


def test_mismatch_then_match_then_locked(stack, people):
    stack.require("A (POST /entries is D-001 G01)", *NEEDED)
    ravi, counter, manju = people["ravi"], people["ravi_counter"], people["manju"]
    scale = next(s["id"] for s in stack.seed["scales"] if s["jeweller_id"] == ravi["id"] and s["resolution_mg"] == 1)

    job = stack.ledger.post("/jobs", headers=headers(stack, ravi), json={
        "design_category": "necklace", "design_description": "e2e capture", "occasion_date": "2027-03-01",
        "karigar_id": manju["id"]})
    assert job.status_code == 201, job.text
    entry = stack.ledger.post("/entries", headers=headers(stack, counter), json={
        "job_id": job.json()["id"], "entry_type": "ISSUE", "purity_ppt": 916, "stone_mg": 0})
    assert entry.status_code == 201, entry.text
    eid = entry.json()["id"]

    def capture(person, value, source, with_scale):
        body = {"entry_id": eid, "value_mg": value, "source": source, **({"scale_id": scale} if with_scale else {})}
        r = stack.ledger.post("/captures", headers=headers(stack, person), json=body)
        assert r.status_code == 201, r.text
        return r.json()

    first = capture(counter, 100000, "PHOTO_OCR", True)
    assert first["entry_status"] in ("DRAFT", "AWAITING_COUNTERPARTY")
    seen = stack.ledger.get(f"/entries/{eid}", headers=headers(stack, manju))
    assert seen.status_code == 200
    assert "100000" not in seen.text, "the karigar saw the shop's reading before sending his own (not blind)"

    second = capture(manju, 99960, "VOICE", False)
    assert second["entry_status"] == "MISMATCH"
    assert "100000" not in second.get("message", ""), "a mismatch may show the difference, never the other number"

    capture(counter, 100000, "PHOTO_OCR", True)
    again = capture(manju, 100000, "VOICE", False)
    assert again["entry_status"] in ("AWAITING_COUNTERPARTY", "DRAFT")  # matched; waiting for signatures

    for person in (counter, manju):
        r = stack.ledger.post("/attestations", headers=headers(stack, person), json={"entry_id": eid})
        assert r.status_code == 200, r.text
    final = stack.ledger.get(f"/entries/{eid}", headers=headers(stack, ravi)).json()
    assert final["entry_status"] == "LOCKED" and final["gross_mg"] == 100000
