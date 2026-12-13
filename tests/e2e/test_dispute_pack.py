"""Dispute pack (plan Task 6): the karigar raises a dispute on J-1042 and either side downloads the
evidence pack PDF with a neutral summary."""
from __future__ import annotations

import io

from .conftest import headers


def test_dispute_then_evidence_pack(stack, people):
    stack.require("A (disputes) and D-003 (pack view)", "POST /disputes", "GET /disputes/{id}/pack")
    job_id = stack.job("J-1042")["id"]
    r = stack.ledger.post("/disputes", headers=headers(stack, people["manju"]),
                          json={"job_id": job_id, "summary": "My scale showed a different return weight."})
    assert r.status_code == 201, r.text
    did = r.json()["id"]
    for who in ("manju", "ravi"):
        pack = stack.ledger.get(f"/disputes/{did}/pack", headers=headers(stack, people[who]))
        assert pack.status_code == 200 and pack.headers["content-type"] == "application/pdf", (who, pack.status_code)
    import pypdf
    text = "\n".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(pack.content)).pages)
    assert "Neutral summary" in text and "J-1042" in text
    for word in ("thief", "chor", "cheat", "fraud"):
        assert word not in text.lower()
    outsider = stack.ledger.get(f"/disputes/{did}/pack", headers=headers(stack, people["lakshmi"]))
    assert outsider.status_code in (403, 404), "another jeweller opened the dispute pack"
