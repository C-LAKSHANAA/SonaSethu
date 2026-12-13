# seed/ — demo data (owner: D)

Deterministic demo data for SonaSetu: 3 jewellers, 6 karigars, 40 jobs, and the golden job J-1042.

```bash
pip install -r seed/requirements-dev.txt     # pytest + hypothesis, for the tests only
python -m seed.generate                       # writes seed/out/seed.json and seed/out/seed.sql
python -m pytest seed                         # 36 tests (1 skipped until packages/finegold exists)
python -m seed.load_via_api --dry-run         # prints the ~1,080 API calls it would make
LEDGER_BASE_URL=http://localhost:8000 SEED_DEV_CODE=... AGENT_TOKEN=... python -m seed.load_via_api
```

Options: `--seed N` changes the numbers (never the structure), `--as-of YYYY-MM-DD` moves every date
(default 2026-12-14, so "next week" is stable). Same inputs give byte-identical output.

## What is in it

| | |
|---|---|
| Jewellers | Ravi Jewellers, Sri Lakshmi Gold, Kaveri Ornaments (owner + counter staff each, two scales, 14 days of check-weights) |
| Karigars | 6; **Manjunath K.** works for all three and is over his 48 h week in the coming week (within it this week), with work from all three jewellers |
| Jobs | 24 closed, 7 in progress, 4 issued, 2 returned, 1 settling (J-1042), 1 disputed, 1 open (J-1043); six design categories |
| Losses | drawn from `shop_prior.json`; one karigar–jeweller pair (Bikash Das, Kaveri) shows rising loss over 4 jobs for Panch's drift check |
| Counter | 3 jobs had a first-round reading mismatch, then a re-weigh |
| Money | payment delays differ by jeweller (Ravi 1–3 days, Lakshmi 5–11) for the trust profiles; settlement options mixed |
| Dust | LOT-07 (Ravi, assayed) and LOT-08 (Kaveri, awaiting assay) |
| Logins | +919000000001 Ravi owner, …002 Ravi counter, …003 Manjunath, …004 his helper, …005 refiner (same as the web fixtures) |

**J-1042 (golden):** issued 100000 mg @916, piece 95200 mg @916, scrap 1500 mg @916, allowed 300 bp, no stones,
no pending dust, settlement proposed and unsigned. Fine values (91600 / 87203 / 1374) are **not** stored: fine gold
is computed only by `packages/finegold` (person A). A test checks them through finegold once it exists.

## Rules kept

- Integers only for `_mg`, `_ppt`, `_bp`, `_paise` (a test walks every field).
- No fine-gold or settlement arithmetic here; the seed stores what people weigh and agree.
- `seed.sql` holds reference data only (parties, relationships, scales, checks, jobs, milestones). Ledger history goes
  through the API with `load_via_api`, so blind capture, both signatures, settlement rules and row-level security apply.
- The loader uses the agent token only to draft milestones; every signature, confirmation and payment is made by the
  human party's own login. Use it against dev only: it needs a dev-only login code.
- Phones, GSTINs, HUIDs and gold rates are fake.

## Assumptions to confirm (A)

1. Table and column names in `seed/sql.py` `TABLES` (until `contracts/schema.sql`).
2. Request bodies and returned id fields in `seed/load_via_api.py` (until `contracts/openapi.yaml`).
3. A dev-only login (`SEED_DEV_CODE` accepted by `/auth/verify` when `ENV=dev`) so the loader can act as each person.
4. Milestone `status` values `DONE` / `PENDING` and the `hours` field (capacity radar input).

`shop_prior.json` values are team estimates until the field interviews.
