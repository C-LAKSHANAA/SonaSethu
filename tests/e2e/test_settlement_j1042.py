"""J-1042 settlement end to end, over HTTP (plan Task 6; golden numbers, plan 3.6)."""
from __future__ import annotations

import io

from .conftest import headers
from .stack import error_code

RATE = 1325000  # paise per gram; the DEMO rate in seed.json
GOLDEN = {"issued_fine_mg": 91600, "piece_fine_mg": 87203, "scrap_fine_mg": 1374, "actual_loss_mg": 3023,
          "actual_loss_bp": 330, "allowed_wastage_mg": 2748, "allowed_wastage_bp": 300, "excess_mg": 275}
SCHEMA_STATUSES = {"PROPOSED", "SIGNED_ONE", "SIGNED_BOTH", "DISPUTED", "CLOSED"}  # contracts/schema.sql


def draft(stack, people) -> dict:
    stack.require("A", "POST /settlements/draft")
    r = stack.ledger.post("/settlements/draft", headers=headers(stack, people["ravi"]),
                          json={"job_id": stack.job("J-1042")["id"], "gold_rate_paise_per_g": RATE})
    assert r.status_code == 201, r.text
    return r.json()


def test_golden_mass_balance_and_band(stack, people):
    s = draft(stack, people)
    assert {k: s.get(k) for k in GOLDEN} == GOLDEN
    if "band" in s:
        assert s["band"] == "BORDERLINE"
    for k, v in s.items():
        if k.endswith(("_mg", "_bp", "_paise", "_paise_per_g")):
            assert type(v) is int, f"{k} is {type(v).__name__}: integers only"


def test_golden_money_follows_the_design(stack, people):
    """Design doc 4.x: wastage margin = allowance - actual loss (negative when exceeded);
    effective earnings = labour + margin valued at the stated rate."""
    s = draft(stack, people)
    assert s["wastage_margin_mg"] == GOLDEN["allowed_wastage_mg"] - GOLDEN["actual_loss_mg"] == -275, \
        f"wastage_margin_mg is {s['wastage_margin_mg']}; J-1042 exceeded its allowance by 275 mg, so it is -275"
    margin_paise = s["wastage_margin_mg"] * RATE // 1000
    assert s["effective_earnings_paise"] == s["labour_earned_paise"] + margin_paise


def test_settlement_status_uses_the_contract_names(stack, people):
    s = draft(stack, people)
    assert s["settlement_status"] in SCHEMA_STATUSES, f"{s['settlement_status']!r} is not one of {sorted(SCHEMA_STATUSES)}"


def test_attest_body_follows_the_contract(stack, people):
    """openapi.yaml: POST /settlements/{id}/attest takes {settlement_option}; who signs comes from the login."""
    s = draft(stack, people)
    r = stack.ledger.post(f"/settlements/{s['id']}/attest", headers=headers(stack, people["ravi"]),
                          json={"settlement_option": "DEDUCT_AT_RATE"})
    assert r.status_code == 200, f"{r.status_code}: {r.text[:300]}"


def _attest(stack, person, sid, side):
    # sends the contract body plus the extra field A's router asks for today, so the flow can continue
    return stack.ledger.post(f"/settlements/{sid}/attest", headers=headers(stack, person),
                             json={"settlement_option": "DEDUCT_AT_RATE", "attesting_party": side})


def test_both_sides_sign_then_it_is_final(stack, people):
    s = draft(stack, people)
    one = _attest(stack, people["ravi"], s["id"], "JEWELLER")
    assert one.status_code == 200, one.text
    assert one.json()["status"] not in ("LOCKED", "SIGNED_BOTH", "CLOSED"), "final after one signature"
    two = _attest(stack, people["manju"], s["id"], "KARIGAR")
    assert two.status_code == 200, two.text
    assert two.json()["status"] in ("LOCKED", "SIGNED_BOTH", "CLOSED")
    again = _attest(stack, people["manju"], s["id"], "KARIGAR")
    assert again.status_code == 409, "signing twice must be refused"


def test_benchmark_agrees_on_borderline(stack, people):
    stack.require("D wiring (A: include the analytics router, D-002)", "GET /analytics/benchmark")
    r = stack.ledger.get("/analytics/benchmark", params={"job_id": stack.job("J-1042")["id"]},
                         headers=headers(stack, people["manju"]))
    assert r.status_code == 200, r.text
    assert r.json()["band"] == "BORDERLINE" and r.json()["actual_loss_bp"] == 330


def test_statement_pdf_shows_the_golden_table(stack, people):
    stack.require("A: include the documents router and the statement view (D-003)", "GET /documents/statement/{id}")
    s = draft(stack, people)
    r = stack.ledger.get(f"/documents/statement/{s['id']}", headers=headers(stack, people["manju"]))
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf", (r.status_code, error_code(r))
    import pypdf
    text = "\n".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(r.content)).pages)
    for g in ("91.600 g", "87.203 g", "1.374 g", "3.023 g", "3.30%", "2.748 g", "0.275 g", "Borderline"):
        assert g in text, g
