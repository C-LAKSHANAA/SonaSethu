# D status (Intelligence, Documents and Delivery)

## Task 1: Seed data
- Done and tested: `seed/` deterministic generator (3 jewellers, 6 karigars, 40 jobs, golden J-1042 exact; multi-jeweller karigar overloaded next week; drift pair; mismatches; lots; dispute), draft `shop_prior.json`, `seed.json` + `seed.sql` (reference data), API loader with dry run. 36 tests incl. Hypothesis over seeds; agent token only drafts.
- Next: Task 2, analytics functions (benchmark_loss, forecast_risk, capacity_signal, trust_profile).
- Blocked on: A for schema.sql column names, openapi request/response shapes, a dev-only login for the loader, and packages/finegold (golden fine check is skipped until then). Field interviews not yet booked.
