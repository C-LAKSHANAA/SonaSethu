"""In-process MOCK of Person A's ledger service, for local demos and tests.

It is NOT the ledger. It serves fixed fixture data shaped like
contracts/openapi.yaml (feat/contract-day) and mimics the rules the real
ledger must enforce, so the agents can be exercised end to end offline:

* the agent token may call GET, paths ending in /draft or /remind, and
  POST /agent-runs; every other write returns 403 FORBIDDEN_ROLE;
* X-On-Behalf-Of scopes data: a karigar (or his helper) sees his jobs with
  every jeweller, a jeweller sees only his own jobs;
* capacity: the karigar sees his load, anyone else only the coarse level.

All gold and money figures below are FIXTURES copied from the shared golden
test (J-1042), not computed here. The real numbers come from packages/finegold.
"""
from __future__ import annotations

import uuid
from typing import Any

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

from ..identity.directory import IdentityDirectory

MOCK_AGENT_TOKEN = "mock-agent-token"

J1, J2, J3 = ("00000000-0000-4000-8000-000000000001", "00000000-0000-4000-8000-000000000002",
              "00000000-0000-4000-8000-000000000003")
K1, K2 = "00000000-0000-4000-8000-000000000101", "00000000-0000-4000-8000-000000000102"

JOB_1042 = "10420000-0000-4000-8000-000000001042"
JOB_1043 = "10430000-0000-4000-8000-000000001043"
JOB_1044 = "10440000-0000-4000-8000-000000001044"
JOB_1050 = "10500000-0000-4000-8000-000000001050"
ENTRY_1042_ISSUE = "e1042000-0000-4000-8000-000000000001"
SETTLEMENT_1042 = "51042000-0000-4000-8000-000000000001"
DISPUTE_1042 = "d1042000-0000-4000-8000-000000000001"

JOBS: list[dict[str, Any]] = [
    {"id": JOB_1042, "job_ref": "J-1042", "jeweller_id": J1, "karigar_id": K1, "design_category": "necklace",
     "occasion_date": "2027-01-20", "status": "RETURNED", "created_at": "2026-11-20T05:30:00Z"},
    {"id": JOB_1043, "job_ref": "J-1043", "jeweller_id": J2, "karigar_id": K1, "design_category": "bangle",
     "occasion_date": "2026-12-22", "status": "IN_PROGRESS", "created_at": "2026-12-01T05:30:00Z"},
    {"id": JOB_1044, "job_ref": "J-1044", "jeweller_id": J3, "karigar_id": K1, "design_category": "chain",
     "occasion_date": "2026-12-24", "status": "IN_PROGRESS", "created_at": "2026-12-03T05:30:00Z"},
    {"id": JOB_1050, "job_ref": "J-1050", "jeweller_id": J1, "karigar_id": K2, "design_category": "ring",
     "occasion_date": "2027-01-05", "status": "IN_PROGRESS", "created_at": "2026-12-05T05:30:00Z"},
]

ACCOUNTS = {
    K1: [
        {"jeweller_id": J1, "jeweller_name": "Ravi Jewellers", "metal_balance_mg": -275, "money_balance_paise": 952000},
        {"jeweller_id": J2, "jeweller_name": "Lakshmi Gold House", "metal_balance_mg": 45000,
         "money_balance_paise": 380000},
        {"jeweller_id": J3, "jeweller_name": "Shree Ornaments", "metal_balance_mg": 12000, "money_balance_paise": 0},
    ],
    K2: [{"jeweller_id": J1, "jeweller_name": "Ravi Jewellers", "metal_balance_mg": 8000,
          "money_balance_paise": 150000}],
}

# Golden test J-1042 (implementation plan 3.6). Fixture values, not computed here.
# Shape of the ledger's POST /analysis/summary (read-only, finegold) for the golden job.
SUMMARY_J1042 = {
    "job_id": JOB_1042, "job_status": "RETURNED", "computed_from": "LOCKED entries only",
    "issued_fine_mg": 91600, "piece_fine_mg": 87203, "scrap_fine_mg": 1374, "returned_fine_mg": 88577,
    "actual_loss_mg": 3023, "actual_loss_bp": 330, "allowed_wastage_mg": 2748, "allowed_wastage_bp": 300,
    "excess_mg": 275, "band": "BORDERLINE", "notes": [],
}
# Shape of one GET /settlements/read row (contracts/schema.sql settlements columns).
SETTLEMENT_ROW_J1042 = {
    "id": SETTLEMENT_1042, "job_id": JOB_1042, "jeweller_id": None, "karigar_id": None,
    "settlement_status": "PROPOSED", "settlement_option": None,
    "labour_paise": 952000, "wastage_margin_mg": -275, "excess_mg": 275,
    "gold_rate_paise_per_g": 1300000, "gold_rate_source": "MOCK fixture rate",
}
# Paths that perform settle / create_job: refused to agents exactly like the real ledger's agent guard.
AGENT_FORBIDDEN_POSTS = ("/settlements/draft", "/jobs", "/jobs/draft")

BENCHMARKS = {
    JOB_1042: {"job_id": JOB_1042, "band": "BORDERLINE", "expected_low_bp": 200, "expected_high_bp": 300,
               "actual_loss_bp": 330,
               "comparables": [{"job_id": "c0000000-0000-4000-8000-000000000001", "loss_bp": 280},
                               {"job_id": "c0000000-0000-4000-8000-000000000002", "loss_bp": 310},
                               {"job_id": "c0000000-0000-4000-8000-000000000003", "loss_bp": 260}],
               "reasons": ["The loss of 3.30% is above the agreed range of 2.00% to 3.00% for cast necklaces.",
                           "One job above the range is not a pattern; no pattern flag is raised."],
               "pattern_flag": False},
}

RISKS = {
    JOB_1042: {"p_late": 0.0, "expected_finish": "2026-12-10", "drivers": []},
    JOB_1043: {"p_late": 0.65, "expected_finish": "2026-12-23",
               "drivers": ["Three jobs are due in the same week", "Setting is behind the usual pace"]},
    JOB_1044: {"p_late": 0.35, "expected_finish": "2026-12-22", "drivers": ["Three jobs are due in the same week"]},
    JOB_1050: {"p_late": 0.1, "expected_finish": "2026-12-28", "drivers": []},
}

CAPACITY = {K1: {"level": "FULL", "utilisation_pct": 130}, K2: {"level": "AVAILABLE", "utilisation_pct": 45}}

ENTRIES = {ENTRY_1042_ISSUE: {"id": ENTRY_1042_ISSUE, "job_id": JOB_1042, "entry_type": "ISSUE",
                              "gross_mg": 100000, "purity_ppt": 916, "entry_status": "LOCKED",
                              "entry_hash": "mock-hash-0001"}}

DISPUTES = {DISPUTE_1042: {"id": DISPUTE_1042, "job_id": JOB_1042, "summary": "Return weight differs"}}


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "details": {}}})


def create_mock_ledger(token: str = MOCK_AGENT_TOKEN, directory: IdentityDirectory | None = None) -> FastAPI:
    app = FastAPI(title="MOCK SonaSetu ledger (agents dev only)")
    directory = directory or IdentityDirectory.from_file()
    app.state.drafts = []          # everything the agents drafted
    app.state.reminders = []
    app.state.agent_runs = []
    # Fault injection for tests: "timeout" makes every call except audit logging
    # time out, "unavailable" answers 503. None = healthy.
    app.state.fault = None

    @app.middleware("http")
    async def agent_rules(request: Request, call_next):
        fault = app.state.fault
        if fault and not request.url.path.startswith("/agent-runs"):
            if fault == "timeout":
                raise httpx.ReadTimeout("MOCK ledger timeout")
            return _error(503, "LEDGER_UNAVAILABLE", "MOCK ledger unavailable")
        auth = request.headers.get("authorization", "")
        if auth != f"Bearer {token}":
            return _error(401, "UNAUTHORIZED", "missing or invalid agent token")
        path = request.url.path
        if request.method != "GET" and path.rstrip("/") in AGENT_FORBIDDEN_POSTS:
            return _error(403, "FORBIDDEN_ROLE", "The agent role cannot perform this action")
        allowed = (request.method == "GET" or path.endswith("/draft") or path.endswith("/remind")
                   or (request.method == "POST" and path in ("/agent-runs", "/agent-runs/log",
                                                             "/analysis/summary")))
        if not allowed:
            return _error(403, "FORBIDDEN_ROLE", "The agent role cannot perform this action")
        return await call_next(request)

    def principal(request: Request):
        party = directory.get(request.headers.get("x-on-behalf-of", ""))
        return party

    def visible_karigar(party) -> str | None:
        if party is None:
            return None
        if party.role == "karigar":
            return party.party_id
        if party.role == "karigar_helper":
            return party.karigar_id
        return None

    def visible_jobs(request: Request) -> list[dict]:
        party = principal(request)
        if party is None:
            return []
        if party.role in ("jeweller_owner", "counter_staff"):
            return [j for j in JOBS if j["jeweller_id"] == party.party_id]
        k = visible_karigar(party)
        return [j for j in JOBS if j["karigar_id"] == k]

    def job_or_404(request: Request, job_id: str):
        for j in visible_jobs(request):
            if j["id"] == job_id:
                return j
        return None

    @app.get("/jobs")
    async def list_jobs(request: Request):
        return visible_jobs(request)

    @app.get("/jobs/{job_id}")
    async def get_job(job_id: str, request: Request):
        job = job_or_404(request, job_id)
        return job if job else _error(404, "NOT_FOUND", "Job not found")

    @app.get("/me/account")
    async def my_account(request: Request):
        k = visible_karigar(principal(request))
        if k is None:
            return _error(403, "FORBIDDEN_ROLE", "Only a karigar has a cross-jeweller account")
        return {"karigar_id": k, "balances_by_jeweller": ACCOUNTS.get(k, [])}

    @app.get("/entries/{entry_id}")
    async def get_entry(entry_id: str, request: Request):
        entry = ENTRIES.get(entry_id)
        if not entry or not job_or_404(request, entry["job_id"]):
            return _error(404, "NOT_FOUND", "Entry not found")
        return entry

    @app.get("/analytics/benchmark")
    async def benchmark(job_id: str, request: Request):
        if not job_or_404(request, job_id) or job_id not in BENCHMARKS:
            return _error(404, "NOT_FOUND", "No benchmark for this job")
        return BENCHMARKS[job_id]

    @app.get("/analytics/risk")
    async def risk(job_id: str, request: Request):
        if not job_or_404(request, job_id):
            return _error(404, "NOT_FOUND", "Job not found")
        return RISKS[job_id]

    @app.get("/analytics/capacity/{karigar_id}")
    async def capacity(karigar_id: str, request: Request):
        cap = CAPACITY.get(karigar_id)
        if cap is None:
            return _error(404, "NOT_FOUND", "Unknown karigar")
        party = principal(request)
        if visible_karigar(party) == karigar_id:
            return cap
        if party and party.role in ("jeweller_owner", "counter_staff") and any(
                j["karigar_id"] == karigar_id for j in visible_jobs(request)):
            return {"level": cap["level"]}
        return _error(403, "FORBIDDEN_ROLE", "Not your karigar")

    @app.get("/disputes/{dispute_id}/pack")
    async def pack(dispute_id: str, request: Request):
        d = DISPUTES.get(dispute_id)
        if not d or not job_or_404(request, d["job_id"]):
            return _error(404, "NOT_FOUND", "Dispute not found")
        return Response(content=b"%PDF-1.4\n% MOCK evidence pack\n", media_type="application/pdf")

    @app.post("/analysis/summary")
    async def analysis_summary(request: Request):
        body = await request.json()
        job = job_or_404(request, str(body.get("job_id")))
        if not job:
            return _error(404, "NOT_FOUND", "Job not found")
        if body.get("job_id") == JOB_1042:
            return SUMMARY_J1042
        return {"job_id": body.get("job_id"), "job_status": job.get("status"), "notes": ["No locked ISSUE entry"]}

    @app.get("/settlements/read")
    async def settlements_read(request: Request, job_id: str | None = None):
        rows = [SETTLEMENT_ROW_J1042] if job_or_404(request, JOB_1042) else []
        rows = [r for r in rows if job_id in (None, r["job_id"])]
        return {"items": rows, "count": len(rows), "total": len(rows)}

    async def _draft(request: Request, kind: str, job_id: str | None):
        body = await request.json()
        if job_id is not None and not job_or_404(request, job_id):
            return _error(404, "NOT_FOUND", "Job not found")
        key = request.headers.get("idempotency-key")
        for d in app.state.drafts:
            if key and d.get("idempotency_key") == key:
                return JSONResponse(status_code=200, content={"id": d["id"], "status": "DRAFT"})
        draft = {"id": str(uuid.uuid4()), "kind": kind, "body": body, "idempotency_key": key,
                 "on_behalf_of": request.headers.get("x-on-behalf-of")}
        app.state.drafts.append(draft)
        return JSONResponse(status_code=201, content={"id": draft["id"], "status": "DRAFT"})

    @app.post("/milestones/draft")
    async def milestone_draft(request: Request):
        body = await request.json()
        return await _draft(request, "milestone", str(body.get("job_id")))

    @app.post("/entries/draft")        # PROPOSED P-1
    async def entry_draft(request: Request):
        body = await request.json()
        return await _draft(request, "entry", str(body.get("job_id")))

    @app.post("/jobs/{job_id}/remind")  # PROPOSED P-1
    async def remind(job_id: str, request: Request):
        if not job_or_404(request, job_id):
            return _error(404, "NOT_FOUND", "Job not found")
        body = await request.json()
        app.state.reminders.append({"job_id": job_id, **body})
        return JSONResponse(status_code=201, content={"status": "QUEUED"})

    @app.post("/agent-runs")
    async def agent_runs(request: Request):
        app.state.agent_runs.append(await request.json())
        return JSONResponse(status_code=201, content={"id": str(uuid.uuid4())})

    # Protected endpoints exist so tests can prove the agent token is refused.
    for path in ("/attestations", "/captures", "/settlements/{sid}/attest", "/milestones/{mid}/confirm",
                 "/payments/upi-request", "/payments/{pid}/confirm", "/lots/{lid}/assay"):
        app.add_api_route(path, lambda: {"status": "SHOULD_NEVER_HAPPEN"}, methods=["POST"])

    return app
