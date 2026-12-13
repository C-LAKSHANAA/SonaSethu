# D status (Intelligence, Documents and Delivery)

## Task 1: Seed data
- Done and tested: `seed/` deterministic generator (3 jewellers, 6 karigars, 40 jobs, golden J-1042 exact; multi-jeweller karigar overloaded next week; drift pair; mismatches; lots; dispute), draft `shop_prior.json`, `seed.json` + `seed.sql` (reference data), API loader with dry run. 36 tests incl. Hypothesis over seeds; agent token only drafts.
- Next: Task 2, analytics functions (benchmark_loss, forecast_risk, capacity_signal, trust_profile).
- Blocked on: A for schema.sql column names, openapi request/response shapes, a dev-only login for the loader, and packages/finegold (golden fine check is skipped until then). Field interviews not yet booked.

## Task 1b: Seed matched to A's contracts
- Done and tested: seed.json uses schema.sql column names; seed.sql now writes only parties, relationships, scales (the rows with no API endpoint), so nothing is loaded twice; loader bodies follow openapi.yaml. 70 tests, including conformance tests that read contracts/ as data.
- Next: Task 2, analytics functions.
- Blocked on: A for contract additions G01–G21 (docs/contract-requests/D-001.md). The live loader refuses to run until they are merged; dry run works now.

## Task 2: Analytics functions
- Done and tested: benchmark_loss (shrinkage k=5, empirical from 20, CUSUM pattern; golden J-1042 = BORDERLINE), forecast_risk (seeded Monte Carlo from own history), capacity_signal, trust_profile (dual-signed only, mutual). 66 tests incl. Hypothesis and an openapi response check.
- Next: Task 3, routers (analytics.py, documents.py) against A's repository interface.
- Blocked on: A for G22 (risk level) and G23 (comparable weight) in D-001; both are additive and the functions work without them.

## Task 3: Routers (analytics part)
- Done and tested: services/ledger/app/routers/analytics.py: GET /analytics/benchmark, /analytics/risk, /analytics/capacity/{karigar_id}, /profiles/{party_id}, with access rules from A's security.py, contract error bodies, and loss bp only through finegold. 21 router tests with a fake repository, run under Python 3.11 with the team's FastAPI 0.109 and pydantic 2.5 pins. Also fixed a seed test that did not compile on Python 3.11.
- Next: Task 4, documents (PDF renderers) together with routers/documents.py and POST /profiles/share.
- Blocked on: A for D-002 (repository methods and fields, 2 lines in main.py to include the router). Flagged an RLS precedence issue and a counter-staff access gap to A.

## Task 4: Documents (+ documents router, Sona Patra sharing)
- Done and tested: app/documents renderers (receipt, J-1042 statement, 3-copy GST challan, dispute pack with neutral summary, Sona Patra) in English with Hindi, ITC-04 CSV, signed share links; routers/documents.py (5 PDFs, ITC-04, share, public check). Byte-identical PDFs across processes; golden HTML for J-1042. 52 tests (PDF ones skip where WeasyPrint cannot load).
- Next: Task 5, Docker Compose and CI (adds Pango and Noto fonts, and runs D's tests in CI).
- Blocked on: A for D-003 (repository views, credentials table, 1 line in main.py) and G24–G27; a native speaker for the Hindi labels.

## Task 5: Infrastructure and CI
- Done and tested: infra/ rewritten (compose with postgres, ledger, agents, web, Prism mock profile; Dockerfiles with Pango and Noto for PDFs, $PORT for Render; DB first-start scripts; one-command up.ps1 / up.sh with -Fixtures, -Mock, -Fresh; env-sync check). CI: gitleaks, ruff, all Python suites, strict schema load, web typecheck/lint/vitest/build/Playwright smoke, Spectral, compose build and start. Render blueprint, Vercel and Supabase steps (infra/DEPLOY.md), a guarded Supabase setup workflow, a daily anchor schedule, and a real post-deploy check. Schema, seed, DB scripts and the CI database job were run against PostgreSQL 16 here; images and the gitleaks/Spectral jobs run for the first time on GitHub (Docker Hub and binary downloads are blocked in D's sandbox).
- Next: Task 6, end-to-end tests (tests/e2e).
- Blocked on: A for D-004 (schema.sql does not load: invalid trigger syntax, missing RLS functions, and a precedence bug that lets any jeweller owner read all entries; a tested patch is in the doc). Hosting accounts (Vercel, Render, Supabase) need creating by the team.

## Task 6: End-to-end tests
- Done and tested: tests/e2e: J-1042 settlement end to end, role boundaries, blind capture, dispute pack, voice milestone via B's simulator (pytest over HTTP), plus 4 Playwright journeys (settlement, Do-Kaanta, water test, customer link); one PASS / FAIL / KNOWN / FIXED / PENDING report; PENDING read from the ledger's live /openapi.json. e2e.yml runs on every PR to main and nightly. Verified here: the harness against a local stand-in of A's ledger (6 pass, 6 real failures, 12 pending, correctly classified) and the browser journeys against a fixtures build (4 pass); live mode and the CI workflow run first on GitHub.
- Next: Task 7, non-code deliverables (field interviews, glossary, prior table, translations, demo script, slides, video).
- Blocked on: A for D-005 (one login can sign for both sides; any jeweller can sign any settlement; the money rule; contract status names), plus the endpoints listed as PENDING.

## Task 7: Non-code deliverables
- Done:
  - Field-interview kit in docs/field/: six reconstructed questions plus the plan's three, a Hindi version, a consent script, a notes template, and a calibration sheet that maps answers onto seed/shop_prior.json.
  - Trade glossary in docs/glossary.md (English, Hindi, Kannada; regional terms marked to confirm).
  - Language review in docs/language-review/: a 153-line sheet of B's messages and D's PDF labels, with automatic placeholder and number checks (no errors found; 18 Hindi and 23 Kannada lines missing) and D's Hindi drafts for the 18.
  - Six-minute demo script, judge-question drill, and the backup demo video (2:03, recorded from the real app, with the scripts to re-record it).
  - D-006 for C, the demo data's benchmark range.
- Still needs people: the two field interviews; native-speaker review of the Hindi and Kannada (then hand to B); updating shop_prior.json from the interviews; pitch slides (skipped for now, on request); rehearsing the demo three times (plan IC5).
- Blocked on: nothing from code; the D-004 and D-005 fixes from A before a live (non-fixtures) demo.
