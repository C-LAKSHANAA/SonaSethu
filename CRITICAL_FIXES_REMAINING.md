# Critical fixes: status

All items from the review of 15 Dec 2026 are fixed in the `feat/real-ledger` branch, with tests:

| Issue | Fix | Test |
|---|---|---|
| One person could sign a settlement as both sides | Side comes from the login token; body value only cross-checked | `test_hisaab.py::test_jeweller_cannot_sign_as_karigar` |
| Two signatures could choose different options | Second signer must sign the same option or dispute | `test_second_signer_must_sign_same_option` |
| Blind reading readable without login | Every entry read needs a login and returns only your own reading | `test_do_kaanta.py::test_unauthenticated_cannot_read_entries` |
| Readings not tagged with who sent them | Each capture stores party and side; one per side per round | `test_one_person_cannot_complete_both_readings` |
| Tolerance 100 mg | 2 x scale resolution, plus purity and stone count must agree | `test_tolerance_is_two_scale_steps_and_mismatch_is_kept` |
| Mismatch could never resolve | New round per mismatch; latest readings decide; history kept | same |
| Unauthenticated reset wiped history | Endpoint removed; locked entries cannot change (ORM guard) | `test_no_reset_endpoint_exists`, `test_locked_entries_cannot_change` |
| Labour, margin and earnings formulas wrong | `finegold.compute_hisaab`: labour = rate x net piece weight; margin = allowed - actual | `packages/finegold/tests/test_settlement.py` |
| Saving metal flagged NEEDS_REVIEW | Only returned > issued needs review | `test_saving_metal_is_normal_and_is_his_margin` |
| Every job returned J-1042's data | Settlement computed from the job's own signed entries | `test_golden_settlement_numbers` |
| Unlimited OTP guesses, default JWT secret, CORS * | Hashed OTPs, 5-try burn, rate limit; production refuses weak secret or open CORS | `test_auth.py` |
| Karigar shown "holding 3.023 g" | Only the excess over the allowance is his to answer for | `test_khata_before_settlement_shows_only_the_excess` |
| Issue screen hid fine gold | Ledger returns net and fine gold on match | `test_full_issue_flow_two_devices` |
| Web app ran on browser-only fake data | Real API with a database; fixtures only when no API base is set | `docs/DEPLOY.md` |
| CI hid failing tests | `continue-on-error` removed from the Python test steps | `.github/workflows/ci.yml` |
