# C status (Frontend and Experience)

## Task 1: shell and login
- Done and tested: Next.js 14 shell in apps/web; phone + 6-digit code login (fixtures until mock exists); role-aware nav + route guard; en/hi/kn switcher; WeightDisplay, PurityChip, StatusBadge, SignatureButton, EvidenceThumbnail. 122 unit tests, typecheck, lint, build green; 360 px browser smoke passes (login, Kannada, karigar blocked from /jobs/new, no horizontal overflow).
- Next: Task 2, Do-Kaanta counter capture (blind), job form, check-weight screen.
- Blocked on: A for contracts/openapi.yaml + mock (to swap provisional types for the generated client); A to confirm /auth/verify response shape and token storage; D for native review of hi/kn strings.

## Task 2: Do-Kaanta counter capture (jeweller side)
- Done and tested: job list, create job (terms in bp/paise), blind capture (photo evidence + typed gross, purity, stones, scale) with "scale not checked today" warning; waiting state polls the entry; mismatch shows only the difference + re-weigh (earlier rounds kept); match shows ledger's agreed values + two-step sign; locked; daily check-weight screen. Blind filter strips any counterparty value from API responses before React sees it. 202 unit/component tests; 360 px browser run of the whole flow on fixtures (incl. J-1042 fine 91.600 g from ledger values).
- Next: Task 3, Mera Khata (karigar view).
- Blocked on: A for the capture/evidence/scales/karigars/entry-view shapes (all ASSUMED in apps/web/src/lib/api/ledger.ts; additive contract request posted). Until then the screens run on fixtures.

## Task 3: Mera Khata (karigar view)
- Done and tested: /khata lists every jeweller (no client filtering) with metal and money balance in direction words, jobs with tap-open history, "waiting for you" list (own reading, sign entry, confirm milestone, settlement link), PDF export from /me/export; karigar side of Do-Kaanta (no scale picker, own wording) reusing the blind flow; /approvals for karigars. Fixed: query cache now cleared on sign-in/out (shared shop phone; stale job almost started a second entry). 231 tests; 360 px two-sided browser run (counter issues -> karigar mismatches, re-weighs, signs -> counter signs -> balance 91.600 g fine), export is a real PDF.
- Next: Task 4, settlement page with Sankey.
- Blocked on: A for /me/account shape + balance sign convention; jeweller-side pending-approvals list endpoint; D for the real export PDF (placeholder in fixtures).

## Task 4: Settlement page
- Done and tested: one SettlementView for both sides (/settlements/{id}, /khata/settlements/{id}): Sankey of fine gold (d3-sankey, layout only; numbers from ledger), allowed vs actual loss, wastage margin, labour and effective earnings, gold rate with source/time, FairLoss band + range + reasons + comparables (D's endpoint), four option cards, two-step sign (second side can only sign the chosen option or dispute), dispute raise, UPI request (shop) with QR + deep link only when upi://pay, INR and amount == ledger amount_paise, karigar confirms receipt. "Prepare settlement" on returned jobs. Golden J-1042 reproduced exactly in screen tests and in a 360 px browser run (both sides, through to closed). 266 tests.
- Next: Task 5, Paani Pariksha water test (client-side).
- Blocked on: A for GET /settlements/{id}, attest body {option}, payment/dispute shapes; D for benchmark response shape. Note: fixtures now seed J-1042 as returned + settling; issue demo is J-1043.

## Task 5: Paani Pariksha water test
- Done and tested: lib/waterTest/physics (water density 15-35 °C, density = W/D x rho_w, rel. uncertainty, mixture-formula karat with Au/Ag/Cu, drop flag at > 2x combined uncertainty; matches the design doc's table and its 0.2% / 1.8% precision figures). 4-step wizard (setup with solid-piece confirm, resolution, temperature, issue/return; weigh in air; tare; in water; result with error band, karat range, NOT_GOLD/IMPLAUSIBLE/LOW_PRECISION messages, comparison with issue reading). Save sends integers only as WATER_TEST evidence. Works with the network off. 305 tests; 360 px browser run (J-1042 22K no drop, ~21K flagged and saved; J-1043 issue then return; brass offline in Kannada).
- Next: Task 6, Muhurat capacity radar.
- Blocked on: A for issue_density on the job (integer g/cm3 x 1000) and WATER_TEST evidence kind. D: real silver/brass/gold sample readings to validate.

## Task 6: Muhurat and capacity radar
- Done and tested: karigar /load (weekly load vs capacity across all his jewellers, stacked by jeweller, exact table, each open job's risk with expected finish, due date and reasons; shows him exactly what jewellers see). Jeweller /karigars (coarse signal per karigar only; risk for his own open jobs only) and the signal next to the karigar picker on New job. Separate parsers per side: the jeweller one keeps only level + busy_until even if the API over-shares (fixture over-shares on purpose; browser run confirms no other jeweller's name or job appears). Risk colours per D: amber > 0.30, red > 0.60. 324 tests; 360 px browser run both sides + Hindi.
- Next: Task 7, public pages (customer status, refiner lot, verify, Sona Patra).
- Blocked on: D for capacity and risk response shapes (and that driver sentences never name other jewellers).

## Task 7: Public pages + Sona Patra
- Done and tested: (public) layout with noindex + no-referrer. /track/{token} customer status (milestones, expected date, HUID; parser drops all gold/money/karigar fields), /lot/{token} refiner (lot weight, jeweller, date only; assay with two-step confirm; recovered <= lot weight), /verify/{entry_id} (VERIFIED only if chain ok + both signed + LOCKED; big red alert with break position; https-only anchor link), /credential/{token} (VALID only if signature ok and not expired). /passport Sona Patra for karigar (menu) and owner (from Karigars), opt-in time-limited share with QR. Malformed tokens never reach the API. 352 tests; 360 px browser run of every page with no login, plus share -> open credential.
- Next: Task 8, PWA and offline (cache Mera Khata, queue captures, install prompt).
- Blocked on: A for public lot/credential endpoints and verify response; D: receipt PDF QR should point to /verify/{entry_id}, credential QR to /credential/{token}.

## Task 8: PWA and offline
- Done and tested: manifest + icons; hand-written service worker (precaches page shells and their static chunks, never touches the ledger API, never stores secret-link pages, offline fallback page); per-person offline copy of Mera Khata (re-parsed on read, wiped at logout); offline capture queue (per person, in order, stable client_request_id, network failure stops and keeps, server refusal set aside with Remove, auto-send on reconnect, banner with Send now, warning before logout with unsent readings); opt-in "keep me logged in on this phone"; install prompt. 366 tests; browser: queued reading auto-sent on reconnect, khata from saved copy after full reload offline, water test offline after reload, cache contains no API or secret-link entries, logout leaves nothing personal.
- Next: Task 9, quality pass (empty/loading/error states, accessibility, low-end phone, Playwright smoke tests with D).
- Blocked on: A to accept client_request_id (idempotency) and captured_offline_at on POST /captures; team decision on "keep me logged in" and token lifetime.

## Task 9: Quality
- Done and tested: shared Loading with spinner and "still working" after 3 s; ErrorBox distinguishes network / no access / data the app did not understand / server message / unexpected; friendly 404 and crash screen; empty states. Playwright suite in apps/web/e2e (15 specs): axe WCAG 2.1 A/AA on every screen in en/hi/kn at 360 px with zero violations, tap targets >= 40 px, keyboard-only login; Do-Kaanta both sides; golden J-1042 settlement through UPI; water test; capacity privacy; public pages; offline queue and saved khata; emulated low-end phone (CPU x6 + slow 3G: first login 5.0 s, login to khata 1.4 s, repeat 0.9 s with 0 bytes). Fixed: a risk reason exposed the karigar's exact load % to jewellers. 373 unit/component tests.
- Next: real-device test on a low-end Android phone; swap fixtures for the generated client when A's contract PR lands.
- Blocked on: A (contract additions listed in earlier entries); D to wire `npm run e2e` into CI (see apps/web/e2e/README.md) and to keep risk reasons shown to jewellers coarse (no hours or %).

## Task 10: settlement API matches the contract and A's ledger
- Done and tested: parser reads the flat contract SettlementProposal (and A's DRAFT/ATTESTED/LOCKED); FastAPI `{detail}` errors read as ApiError; draft sends job_id + integer gold_rate_paise_per_g + gold_rate_source; attest sends settlement_option and attesting_party taken from the logged-in role only (interim, D-005); jeweller-side draft form (rupees -> whole paise, source required); drafted settlement cached so the page opens without GET; page keeps the last copy when the ledger cannot be asked again; fixtures use the flat shape.
- Blocked on: A for GET /settlements/{id}, gold_rate_source, statuses, attesting_party removal (C-001, D-005).

## Task 11: login lifetime
- Done and tested: warning 15 min before the 24 h token ends with "Log in again now"; at expiry online the person is logged out with unsent readings kept and, if the same person logs back in, returned to the same page (never another person's); at expiry offline they stay and can read saved copies, and are asked to log in when back online (also after a reload offline); 401 goes the same way; /login/link#phone=&code= magic-link landing (code wiped from the address bar at once). No refresh endpoint exists on A, so none is used.
- Blocked on: A to confirm the magic-link format (C-001 2.1).

## Task 12: settlement workflow
- Done and tested: sign review lists labour, effective earnings, gold rate with source, who signs, and that the signature is final; "Where this stands" timeline from the ledger's status (times only when sent; "one side signed" when A does not say which); /settlements for the shop groups jobs into to prepare / being signed / disputed / closed from GET /jobs.

## Task 13: agent read-only view
- Done and tested: permission table (agents read, draft, remind; never sign, lock or pay); guardLedger refuses an agent's sign/lock/pay call on the phone before any request; agent login lands on /agent with "Agent · read-only", may/never lists with reasons, read-only drafts, and no sign/lock/attest/pay control anywhere; people see "Drafted by an agent: needs your signature". Fixture agent 9000000006; the fixture ledger refuses agents every signature and payment.
- Blocked on: A to refuse agents on attest/lock/payment server-side (C-001 2.3) and to send drafted_by_agent.

## Task 14: role indicators, not-on-server states, contract request
- Done and tested: RoleBadge in the header (role, can / cannot); missing routes (FastAPI 404 "Not Found", 405) shown as "not switched on yet on the server", real 404s keep their words; khata uses /me/account and only if the server lacks it /khata/{own id}; D-006 demo range 1.90%-3.10%. Request to A: docs/contract-requests/C-001.md.

## Task 15: offline and auth-required actions
- Done and tested: readings queue offline (and after an ended login) and send on reconnect; signatures, locks, payments, drafts and disputes are never queued: offline their controls are replaced by the reason and come back with the network; ended login says to log in again; public link pages unaffected.

## Task 16: Playwright
- Done and tested: new specs auth (magic link, broken link, expiry warning + return, ended login online, other person after expiry, offline ended login with saved khata), settlement-workflow (J-1044 draft validation, review, timeline, settlements list), agent (read-only page, no controls, cannot open settlements, agent draft -> shop sees label and signs), offline-actions (sign/dispute/draft gated offline and restored); a11y sweeps for /settlements, the draft form and /agent in en/hi/kn. Fixture J-1044 (same weights as J-1042, karigar Abdul Rahim) waits for a draft. 551 unit/component tests, 28 Playwright tests, typecheck, lint, build green.
- Next: swap ASSUMED fields as C-001 items land; real-device check of the expiry and offline screens.

## Task 17: demo feedback fixes (on top of main after #41-#44)
- Done and tested: login fills in the demo code 123456 for the seeded demo numbers (and whenever the ledger says demo_code); karigar "To sign" no longer crashes after Mera Khata (both pages shared the "account" cache in different shapes; now one useMyAccount loader, which also works offline); scale check shows the passing range for the chosen scale and why (ledger rule: 2 x resolution, or a per-scale tolerance_mg once C-002 lands); Karigars tab has a graph of the shop's own open jobs per karigar coloured by his busy level (privacy unchanged: no other shop's work); assigned jobs reach the karigar's Mera Khata (e2e). Also: login header no longer scrolls sideways at 360 px; "Reset sample data" is a full-size tap target; Playwright starts with the guided tours marked as seen and the a11y sweep sets the language the way Settings does; J-1042 e2e waits for the karigar's signature before logging out.
- Blocked on: A for C-002 (tolerance_mg per scale).
