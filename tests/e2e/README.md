# tests/e2e (owner: D)

End-to-end scenarios against a **running** stack (plan Task 6). Nothing here imports service code: the
scenarios talk HTTP to the ledger and the agents, and drive the web app in a real browser.

| Scenario | File | Needs |
|---|---|---|
| J-1042 settlement end to end: golden numbers, band, money, both sign, benchmark, statement PDF | `test_settlement_j1042.py` | ledger |
| Role boundaries: karigar sees all his jobs, a jeweller only his own; the agent token cannot sign; nobody signs for the other side | `test_role_boundaries.py` | ledger |
| Blind capture: readings differ, re-weigh, match, both sign, locked | `test_blind_capture.py` | ledger |
| Dispute and evidence pack | `test_dispute_pack.py` | ledger |
| Voice milestone through B's WhatsApp simulator ("J-1043 casting ho gaya", then haan / nahi) | `test_voice_milestone.py` | agents |
| Browser: J-1042 settlement on both sides, Do-Kaanta, water test, customer link | `web/specs/journeys.spec.ts` | web |

## Results

`report.py` merges both runners into one table:

| Result | Meaning | Fails CI |
|---|---|---|
| PASS | works end to end | no |
| FAIL | broken and not yet reported | **yes** |
| KNOWN | broken, listed in `known_failures.txt` with where it was reported | no |
| FIXED | listed as known but passes now; delete the line | no |
| PENDING | an endpoint it needs is not served yet. Read from the ledger's live `/openapi.json`; names the owner | no |

## Run them locally

Start the stack first. To run every browser journey end to end, use fixtures mode:

```powershell
.\infra\up.ps1 -Fixtures
$env:JWT_SECRET = (Select-String '^JWT_SECRET=' infra/.env).Line.Split('=')[1]
pip install -r tests/e2e/requirements.txt
python -m pytest tests/e2e --junitxml=tests/e2e/results/api.xml
cd tests/e2e/web; npm ci; npx playwright install chromium; npx playwright test; cd ../../..
python tests/e2e/report.py tests/e2e/results/api.xml tests/e2e/web/results/web.json
```

Settings (all optional, with defaults for a stack started by the up scripts): `E2E_LEDGER_URL`,
`E2E_AGENTS_URL`, `E2E_WEB_URL`, `E2E_WEB_MODE` (`fixtures` or `live`) and `E2E_AGENTS_LEDGER` (`mock` when the
agents run with `USE_MOCK_LEDGER=1`). Logins are signed with the stack's own `JWT_SECRET`, with the same claims
as `/auth/verify`, as A's tests do. With no stack running, a plain `pytest` skips every scenario with a hint.

## In CI

`.github/workflows/e2e.yml` runs on every pull request to `main`, nightly at 02:15 IST, and by hand. It starts
the whole stack with Docker Compose (the web built on fixtures, and the agents on B's in-process ledger until
A's milestone endpoints exist) and writes the report on the run's **Summary** page. The results, traces and
service logs are kept as an artifact for 14 days.

**The evening check (plan section 10):** open the latest nightly E2E run, read the Summary, and post the FAIL,
FIXED and newly PENDING lines in the team chat.
