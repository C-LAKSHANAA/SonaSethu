# services/ledger/app/analytics (owner: D)

Pure functions for plan Task 2: no database, network or files. A's service (through the routers in Task 3)
reads the data with the repository layer and passes it in. Fine gold and loss basis points are computed only
by `packages/finegold`; these functions take them as inputs.

| Function | Answers | Output |
|---|---|---|
| `benchmark_loss(category, weight_mg, loss_bp, history, prior, *, technique, purity_ppt, pending_recoverable_bp=0, karigar_id, jeweller_id, job_id, closed_at)` | Is this loss normal for this kind of work? (Panch, design doc 5.7) | `Benchmark`: band, expected_low_bp, expected_high_bp, actual_loss_bp, comparables, reasons, pattern_flag |
| `forecast_risk(job_plan, milestone_history, load_factor, today, n_sims=1000, seed=None)` | Will this job miss its due date? (Muhurat, 5.6) | `RiskForecast`: p_late, expected_finish, drivers, level |
| `capacity_signal(demand_hours_next_7d, capacity_hours_per_week)` | How full is the karigar's coming week? | `CapacitySignal`: level, utilisation_pct (`for_jeweller()` gives the level only) |
| `trust_profile(role, events)` | Sona Patra for a karigar or a jeweller (5.9) | `Profile`: components, reasons |

Each result has `to_dict(...)` giving the response body in `contracts/openapi.yaml`.

## Rules kept

- **Golden J-1042:** a loss of 330 bp against the shop prior (necklace, handmade, 60–120 g, 22K: 250 ± 60 bp)
  gives usual range 1.90%–3.10%, upper limit 3.49%, band **BORDERLINE**.
- **Shrinkage:** k = 5. Fewer than 20 like jobs: mean and spread blended with the prior. 20 or more: nearest-rank
  quantiles (p25–p75 usual, p95 upper).
- **Pending recovery** is subtracted before judging. **A single high loss never sets the pattern flag:** that takes
  a one-sided CUSUM rising over at least 3 consecutive jobs on the same account and reaching 2 sd. In the seed
  data only the Bikash Das–Kaveri pair is flagged.
- **Reasons** are plain sentences with the numbers behind them. They never name or describe a person. A test
  checks for blame words.
- **Thresholds are rounded first,** so the band always agrees with the percentage shown.
- **Risk:** the karigar's own durations are used once there are 3 for a step, otherwise a template triangular.
  AMBER above 0.30, RED above 0.60. Drivers have no hours or percentages, because jewellers see them too.
- **Profiles** count dual-signed events only. They are mutual, and there is no single score.

## Router

`services/ledger/app/routers/analytics.py` serves these endpoints, each with the same rules:
- `GET /analytics/benchmark?job_id=`: the job's jeweller and karigar see the same evidence.
- `GET /analytics/risk?job_id=`: same access as the benchmark.
- `GET /analytics/capacity/{karigar_id}`: the karigar sees the percentage; a jeweller who works with him sees
  the level only.
- `GET /profiles/{party_id}`: own profile only.

Data comes through A's repository (see `docs/contract-requests/D-002.md`), and loss basis points come only from
finegold. Until A wires the repository, the router answers `503 REPOSITORY_NOT_WIRED`.

## Tests

```bash
pip install -r seed/requirements-dev.txt
$env:PYTHONPATH="packages"   # PowerShell; finegold for the golden checks
python -m pytest services/ledger/app/analytics
```

The 87 tests (66 for the functions, 21 for the router) include Hypothesis properties (band monotone in loss, more load or less time never lowers risk,
unsigned events never change a profile) and a contract test against `contracts/openapi.yaml`.
