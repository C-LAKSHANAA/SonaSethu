"""What the seed needs from contracts/ that is not there yet (owner of contracts/: person A).

One list, used three ways:
- seed/load_via_api.py tags each call that depends on a gap, and refuses to run against a server
  until every gap it uses is marked closed (pass --gaps-closed G1,G2,... once A has merged them);
- seed/tests/test_contract_conformance.py checks every other field against contracts/openapi.yaml
  and contracts/schema.sql, and checks that each gap really is missing there;
- docs/contract-requests/D-001.md is the request to A; a test checks it mentions every gap id.

Kinds:
  endpoint        a path + method that does not exist
  request_field   a request body field the operation does not define
  optional_field  a field the operation marks required but that one side cannot have
  response_field  a field the response does not return
  column          a table column that does not exist (data stays in seed.json until then)
  behaviour       not visible in the schema (a dev-only login)
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Gap:
    id: str
    kind: str
    target: str  # "POST /jobs", or a table name
    field: str | None
    why: str


GAPS: tuple[Gap, ...] = (
    # --- API: the loader cannot run without these
    Gap("G01", "endpoint", "POST /entries", None,
        "Nothing opens a ledger entry: POST /captures needs an existing entry_id. Proposed body "
        "{job_id, entry_type, purity_ppt, stone_mg} returning {id}; the first capture could also open it."),
    Gap("G02", "request_field", "POST /jobs", "karigar_id",
        "A job is given to one karigar (jobs.karigar_id is NOT NULL), but the create body has no karigar."),
    Gap("G03", "request_field", "POST /jobs", "allowed_wastage_bp",
        "Agreed wastage is the core term of a job; settlement and benchmark need it (JobSnapshot has it)."),
    Gap("G04", "request_field", "POST /jobs", "labour_rate_paise_per_g",
        "Labour is agreed per gram when the job is given; settlement needs it."),
    Gap("G05", "request_field", "POST /jobs", "technique",
        "Benchmark compares like with like (JobSnapshot.technique, OpenJob.technique)."),
    Gap("G06", "request_field", "POST /jobs", "due_date",
        "Risk forecast and capacity need a due date (OpenJob.due_date); occasion_date is the customer's event."),
    Gap("G07", "optional_field", "POST /captures", "scale_id",
        "The karigar (or helper) reads the jeweller's display or his own scale; he cannot name the jeweller's "
        "scale id. Make scale_id optional, required only for the jeweller side."),
    Gap("G08", "request_field", "POST /settlements/draft", "pending_recoverable_mg",
        "Dust sent to the refiner is subtracted before loss is judged (lot_jobs.pending_recoverable_mg)."),
    Gap("G09", "response_field", "POST /payments/upi-request", "payment_id",
        "POST /payments/{id}/confirm needs the payment id, but the request returns only upi_string and qr_code."),
    Gap("G10", "request_field", "POST /lots", "refiner_id",
        "A lot goes to one refiner; POST /lots/{id}/assay is made by that refiner (assays.refiner_id)."),
    Gap("G11", "behaviour", "POST /auth/verify", None,
        "Dev-only login: accept SEED_DEV_CODE as the code for any seeded phone when ENV=dev, never otherwise, "
        "so the loader can act as each person and every signature is still made by that person's own token."),
    Gap("G22", "response_field", "GET /analytics/risk", "level",
        "GREEN / AMBER (p_late > 0.30) / RED (> 0.60), so web and agents use the same thresholds."),
    Gap("G23", "response_field", "GET /analytics/benchmark", "comparables.weight_mg",
        "Each comparable job's weight, so both sides can see the comparison is like for like."),
    Gap("G24", "response_field", "POST /profiles/share", "token",
        "C's passport page builds its own link from the token (contract returns only credential_url and qr_code)."),
    Gap("G25", "response_field", "POST /profiles/share", "expires_at",
        "C shows when the shared link stops working."),
    Gap("G26", "endpoint", "GET /public/credentials/{token}", None,
        "Public check of a shared Sona Patra (no login): holder, role, dates, signature_ok, components. C's page calls it."),
    Gap("G27", "endpoint", "GET /public/credentials/{token}/pdf", None,
        "Printable Sona Patra with its QR code."),
    # --- schema: stored in seed.json until the columns exist
    Gap("G12", "column", "jobs", "job_ref",
        "People say 'J-1042', not a uuid. Server-assigned, unique per jeweller."),
    Gap("G13", "column", "jobs", "allowed_wastage_bp", "Same as G03."),
    Gap("G14", "column", "jobs", "labour_rate_paise_per_g", "Same as G04."),
    Gap("G15", "column", "jobs", "technique", "Same as G05."),
    Gap("G16", "column", "jobs", "due_date", "Same as G06."),
    Gap("G17", "column", "milestones", "estimated_minutes",
        "Capacity radar needs work-hours per step (OpenJob.estimated_remaining_hours). Integer minutes."),
    Gap("G18", "column", "parties", "capacity_hours_per_week",
        "Karigar's own weekly hours for the capacity radar (AVAILABLE / BUSY / FULL)."),
    Gap("G19", "column", "parties", "jeweller_id",
        "Which shop a counter_staff works for; row-level security needs it."),
    Gap("G20", "column", "parties", "karigar_id",
        "Which karigar a karigar_helper captures for; the helper may capture but never signs."),
    Gap("G21", "column", "parties", "gstin",
        "Jeweller's GSTIN for the job-work challan and ITC-04 export."),
)

BY_ID = {g.id: g for g in GAPS}
