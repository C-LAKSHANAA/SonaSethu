"""Documents: golden J-1042 numbers, English with Hindi alongside, deterministic bytes, GST rules."""
from __future__ import annotations

import dataclasses
import hashlib
import io
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from .. import (html_challan, html_credential, html_dispute_pack, html_receipt, html_statement, itc04_csv,
                neutral_summary, render_challan_pdf, render_credential_pdf, render_dispute_pack_pdf,
                render_receipt_pdf, render_statement_pdf)
from .. import credential as cred
from .. import fmt
from ..models import ChallanDoc, Itc04Job, Party
from . import fixtures as F

GOLDEN_DIR = Path(__file__).with_name("golden")
needs_pdf = pytest.mark.skipif(not F.PDF_OK, reason=F.NEEDS_PDF)
GOLDEN = ["100.000 g", "95.200 g", "1.500 g", "91.600 g", "87.203 g", "1.374 g", "3.023 g", "3.30%", "2.748 g",
          "3.00%", "0.275 g"]


def pdf_text(pdf: bytes) -> str:
    pypdf = pytest.importorskip("pypdf")
    return "\n".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(pdf)).pages)


# ------------------------------------------------------------------ formatting


def test_formatting_is_integer_only():
    assert fmt.grams(91600) == "91.600 g" and fmt.grams(-275) == "-0.275 g" and fmt.grams(1234567) == "1,234.567 g"
    assert fmt.rupees(4284000) == "₹42,840.00" and fmt.rupees(121370000) == "₹12,13,700.00" and fmt.rupees(5) == "₹0.05"
    assert fmt.pct_bp(330) == "3.30%" and fmt.purity(916) == "916 (22K)"
    for bad in (91.6, "91600", True):
        with pytest.raises(TypeError):
            fmt.grams(bad)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        from datetime import datetime
        fmt.when(datetime(2026, 1, 1))  # naive time: the contract says UTC


# ------------------------------------------------------------------ statement (golden)


def test_statement_reproduces_the_j1042_table():
    h = html_statement(F.STATEMENT)
    for s in GOLDEN + ["₹42,840.00", "₹39,196.25", "₹13,250.00 / g", "Borderline", "1.90%", "3.10%", "₹3,643.75"]:
        assert s in h, s
    assert "DEMO rate (not market data)" in h  # the rate always shows its source


@needs_pdf
def test_statement_pdf_text_has_golden_numbers_and_hindi():
    text = pdf_text(render_statement_pdf(F.STATEMENT))
    for s in GOLDEN + ["Borderline"]:
        assert s in text, s
    assert "हिसाब" in text and "शुद्ध सोना" in text


def test_statement_html_matches_committed_golden_file():
    """The HTML is the stable artefact across machines (PDF bytes depend on installed fonts)."""
    GOLDEN_DIR.mkdir(exist_ok=True)
    path = GOLDEN_DIR / "statement_J-1042.html"
    h = html_statement(F.STATEMENT)
    if os.environ.get("UPDATE_GOLDEN") == "1" or not path.exists():
        path.write_text(h, encoding="utf-8")
    assert h == path.read_text(encoding="utf-8"), "run with UPDATE_GOLDEN=1 after an intended change, and review the diff"


# ------------------------------------------------------------------ receipt


def test_receipt_has_every_field_the_plan_lists():
    h = html_receipt(F.RECEIPT)
    for s in ("J-1042", "100.000 g", "916 (22K)", "91.600 g", F.RECEIPT.scale_id, "18 Sep 2026", F.HASH,
              "20 Nov 2026, 11:01 IST", "20 Nov 2026, 11:03 IST", "Weighing receipt", "तौल रसीद", "<svg"):
        assert s in h, s


def test_unsigned_side_says_so():
    d = dataclasses.replace(F.RECEIPT, signatures=(F.RECEIPT.signatures[0], dataclasses.replace(F.RECEIPT.signatures[1], signed_at=None)))
    assert "Not signed yet" in html_receipt(d)


def test_text_is_escaped():
    d = dataclasses.replace(F.RECEIPT, karigar=Party("<script>alert(1)</script>"))
    h = html_receipt(d)
    assert "<script>" not in h and "&lt;script&gt;" in h


# ------------------------------------------------------------------ challan


def test_challan_has_gst_fields_and_three_copies():
    h = html_challan(F.CHALLAN)
    for s in ("RJ/2627/000042", "20 Nov 2026", "29AAAAA0001A1Z5", "12 Avenue Road", "Manjunath K.", "7108",
              "100.000 g", "₹12,13,700.00", "Job work, not a sale", "धारा 143", "19 Nov 2027"):
        assert s in h, s
    assert h.count('class="page"') == 3
    assert "ORIGINAL FOR CONSIGNEE" in h and "DUPLICATE FOR TRANSPORTER" in h and "TRIPLICATE FOR CONSIGNER" in h


@pytest.mark.parametrize("change", [
    {"challan_number": "RJ/2627/0000000042"},  # 18 characters
    {"challan_number": "RJ 42"},
    {"consigner": Party("Ravi Jewellers", gstin=None, address="x")},
    {"consigner": Party("Ravi Jewellers", gstin="29AAAAA0001A1X5", address="x")},
    {"consignee": Party("Manjunath K.", gstin="NOTAGSTIN", address="x")},
    {"consignee": Party("Manjunath K.")},  # no address
])
def test_challan_rejects_what_rule_55_does_not_allow(change):
    with pytest.raises(ValueError):
        dataclasses.replace(F.CHALLAN, **change)


@needs_pdf
def test_challan_pdf_has_three_pages():
    pypdf = pytest.importorskip("pypdf")
    assert len(pypdf.PdfReader(io.BytesIO(render_challan_pdf(F.CHALLAN))).pages) == 3


# ------------------------------------------------------------------ dispute pack


def test_neutral_summary_shows_both_numbers_and_the_gap():
    s = neutral_summary(F.DISPUTE.readings, F.DISPUTE.check_weights)
    assert s[0] == "Issue: both sides read 52.000 g."
    assert s[1] == ("Piece returned: the jeweller side read 49.800 g and the karigar side read 50.050 g; "
                    "they differ by 0.250 g.")
    assert s[2] == "Counter scale (1 mg) read 50.001 g for the 50.000 g check weight on 05 Dec 2026 (off by 0.001 g)."
    blame = ("theft", "steal", "cheat", "fraud", "suspicious", "dishonest", "lied", "fault", "blame")
    assert not any(w in x.lower() for x in s for w in blame)


def test_neutral_summary_is_symmetric():
    swapped = [dataclasses.replace(r, side={"jeweller": "karigar", "karigar": "jeweller"}[r.side]) for r in F.DISPUTE.readings]
    a, b = neutral_summary(F.DISPUTE.readings), neutral_summary(swapped)
    assert "0.250 g" in a[1] and "0.250 g" in b[1]


def test_dispute_pack_contains_the_whole_timeline():
    h = html_dispute_pack(F.DISPUTE)
    for s in ("J-1017", "Karigar side", "49.800 g", "50.050 g", "50.001 g", "casting", "polishing",
              "Mera kaanta 50 gram 50 dikha raha hai.", "data:image/png;base64,", "Re-weigh together", "mediator",
              "निष्पक्ष सारांश"):
        assert s in h, s
    if F.PDF_OK:
        assert pdf_text(render_dispute_pack_pdf(F.DISPUTE)).count("0.250 g") >= 1


# ------------------------------------------------------------------ credential


def test_credential_document():
    h = html_credential(F.CREDENTIAL)
    for s in ("Manjunath K.", "38 jobs", "92%", "12 Jan 2027", "सोना पत्र", F.CREDENTIAL.url, "<svg"):
        assert s in h, s
    assert "J-10" not in h  # a summary, never the underlying jobs
    if F.PDF_OK:
        assert pdf_text(render_credential_pdf(F.CREDENTIAL))


def test_tokens_verify_and_forgeries_fail():
    secret = b"k" * 32
    token, tid = cred.new_token(secret)
    assert len(token) == 44 and all(c.isalnum() or c in "-_" for c in token)
    assert cred.token_id_if_valid(token, secret) == tid
    assert cred.token_id_if_valid(token, b"x" * 32) is None
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
    for i in range(len(token)):  # every one-character change is rejected, including base64's spare bits
        for ch in alphabet:
            if ch != token[i]:
                assert cred.token_id_if_valid(token[:i] + ch + token[i + 1:], secret) is None, (i, ch)
    assert cred.token_id_if_valid("short", secret) is None
    assert cred.token_id_if_valid("!" * 44, secret) is None


def test_snapshot_seal_detects_any_change():
    secret = b"k" * 32
    snap = {"holder_name": "Manjunath K.", "components": [{"key": "on_time_rate", "value_text": "92%"}]}
    s = cred.seal(snap, secret)
    assert cred.sealed_ok(dict(snap), s, secret)
    assert not cred.sealed_ok({**snap, "holder_name": "Manjunath"}, s, secret)


def test_no_secret_no_sharing(monkeypatch):
    monkeypatch.delenv("CREDENTIAL_SECRET", raising=False)
    with pytest.raises(cred.SecretMissing):
        cred.new_token()
    monkeypatch.setenv("CREDENTIAL_SECRET", "short")
    with pytest.raises(cred.SecretMissing):
        cred.new_token()


# ------------------------------------------------------------------ ITC-04


def test_itc04_csv_exact():
    expected = (
        "table,job_worker_gstin,job_worker_state,job_worker_type,challan_number,challan_date,goods_type,description,hsn,uqc,"
        "quantity,taxable_value_inr,original_challan_number,original_challan_date,jw_challan_number,jw_challan_date,"
        "nature_of_job,losses_uqc,losses_quantity\n"
        "4,29BBBBB0002B1Z6,Karnataka (29),Registered,RJ/2627/000007,2026-10-02,Inputs,Gold 22K for making two bangles,7108,"
        "GMS,40.000,485500.00,,,,,,,\n"
        "4,,Karnataka (29),Unregistered,RJ/2627/000042,2026-11-20,Inputs,Gold 22K for making one temple necklace,7108,"
        "GMS,100.000,1213700.00,,,,,,,\n"
        "5A,,Karnataka (29),Unregistered,,,,Gold 22K for making one temple necklace,7108,GMS,96.700,,RJ/2627/000042,"
        "2026-11-20,,,Making of gold jewellery,GMS,3.300\n")
    assert itc04_csv(F.ITC04) == expected
    assert itc04_csv(reversed(F.ITC04)) == expected  # order of input does not matter


def test_itc04_rejects_impossible_returns_and_bad_challans():
    j = F.ITC04[0]
    with pytest.raises(ValueError):
        itc04_csv([dataclasses.replace(j, quantity_mg=90000)])
    with pytest.raises(ValueError):
        itc04_csv([dataclasses.replace(j, challan_number="X" * 17)])


# ------------------------------------------------------------------ determinism


@needs_pdf
@pytest.mark.parametrize("render,doc", [(render_receipt_pdf, F.RECEIPT), (render_statement_pdf, F.STATEMENT),
                                        (render_challan_pdf, F.CHALLAN), (render_dispute_pack_pdf, F.DISPUTE),
                                        (render_credential_pdf, F.CREDENTIAL)])
def test_same_input_same_pdf_bytes(render, doc):
    a, b = render(doc), render(doc)
    assert a.startswith(b"%PDF") and a == b


@needs_pdf
def test_same_pdf_bytes_across_fresh_processes():
    """Font subsets once carried the render time; two separate Python processes must agree."""
    pkg = __package__.rsplit(".", 1)[0]  # "documents" or "ledger.app.documents", depending on __init__ files
    root = Path(__file__).resolve().parents[2 + pkg.count(".")]
    code = (f"import sys, hashlib; sys.path.insert(0, {str(root)!r}); "
            f"from {pkg}.render import render_statement_pdf; from {pkg}.tests.fixtures import STATEMENT; "
            "print(hashlib.sha256(render_statement_pdf(STATEMENT)).hexdigest())")
    env = {k: v for k, v in os.environ.items() if k != "SOURCE_DATE_EPOCH"}
    runs = {subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, check=True).stdout.strip()
            for _ in range(2)}
    assert len(runs) == 1 and len(next(iter(runs))) == 64
