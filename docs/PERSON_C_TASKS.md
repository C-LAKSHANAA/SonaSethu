# Person C (Frontend & Experience) - Remaining Tasks

**Owner:** Person C (Frontend Lead)  
**Scope:** `apps/web/` (100% responsibility)  
**Status:** 9/13 feature areas complete; 373 unit + 10 e2e tests passing

---

## ✅ COMPLETED (Ready in Production)

| Task | Status | Tests | Notes |
|------|--------|-------|-------|
| Task 1: Shell & Login | ✅ Done | 122 | Multi-language (en/hi/kn), role-aware nav |
| Task 2: Do-Kaanta (Jeweller Capture) | ✅ Done | 202 | Blind double-entry, check-weight, J-1042 ✓ |
| Task 3: Mera Khata (Karigar View) | ✅ Done | 231 | PDF export, two-sided balance tracking |
| Task 4: Settlement (Sankey + Sign) | ✅ Done | 266 | Golden J-1042 exact match, UPI flow |
| Task 5: Paani Pariksha (Water Test) | ✅ Done | 305 | Physics-based, 4-step wizard, offline support |
| Task 6: Muhurat Capacity Radar | ✅ Done | 324 | Privacy-filtered, coarse signals only |
| Task 7: Public Pages + Sona Patra | ✅ Done | 352 | /track, /lot, /verify, /credential, noindex |
| Task 8: PWA & Offline | ✅ Done | 366 | Service worker, queue, cache, reconnect auto-send |
| Task 9: Quality Pass | ✅ Done | 373 | WCAG 2.1 A/AA (10 e2e specs), <5s low-end phone |

**Tests Summary:**
- 27 unit/component test files
- 10 Playwright e2e specs (accessibility, offline, performance, all languages)
- 0 WCAG violations
- 0 performance violations (CPU x6 + 3G: first login 5s, repeat 0.9s)

---

## 🚫 BLOCKED (Waiting on Other Teams)

### **On Person A (Ledger Lead)** ⏳
1. **OpenAPI contract** (`contracts/openapi.yaml` completion)
   - Needed to generate types with `openapi-typescript`
   - Current: Provisional types in `src/lib/api/types.ts` (manual)
   - Impact: Cannot use real ledger API until contract is finalized
   
2. **API shape confirmations:**
   - `/auth/verify` response (token format, storage strategy)
   - `/captures` acceptance of `client_request_id` + `captured_offline_at`
   - `/me/account` shape + balance sign convention
   - Jeweller-side pending-approvals endpoint
   - `GET /settlements/{id}` + attest body shape
   - Issue density on job (`issue_density` as integer)
   - `WATER_TEST` evidence kind validation

### **On Person D (Infrastructure Lead)** ⏳
1. **CI/CD e2e integration**
   - Current: CI.yml runs `npm run lint/typecheck/test/build` only
   - Needed: Add `npm run e2e` for Playwright tests
   - Suggested job in `/apps/web/e2e/README.md` awaits wiring

2. **Native speaker review** (hi/kn strings)
   - 373+ strings drafted in `src/lib/i18n/dictionaries.ts`
   - Ready for review before production

3. **Response shapes** from D's services:
   - Benchmark/FairLoss response structure
   - Capacity response (must keep risk coarse: level + busy_until only)
   - Receipt PDF QR → `/verify/{entry_id}`
   - Credential QR → `/credential/{token}`

---

## 📋 REMAINING PERSON C TASKS

### **Priority 1: Real-Device Testing** (Can start now)
**What:** Test on actual low-end Android phone (360px)  
**Why:** Playwright emulation ≠ real device  
**Check:**
- [ ] 360px layout on actual screen
- [ ] Touch target sizes (40px minimum)
- [ ] Keyboard navigation (virtual keyboard pop-up)
- [ ] Offline queue sync behavior
- [ ] Service worker caching on real device

**Where:** Any job in `apps/web/e2e` can be opened on a low-end phone

---

### **Priority 2: Swap Fixtures → Generated Types** (Blocked on A, then start)
**What:** Replace manual types with OpenAPI codegen  
**Files affected:**
- `src/lib/api/types.ts` (delete manual definitions)
- All API call sites use generated types
- Run full test suite post-swap

**Steps:**
1. Wait for A to merge contract PR + configure openapi-typescript
2. Run codegen: `npm run generate-types` (or similar)
3. Update all 27 test files to use new types
4. Verify all tests still pass (should be 1:1 replacement)
5. Remove `ASSUMED` comments in code

**Estimated:** 4-6 hours once A's PR lands

---

### **Priority 3: Session Management Security Review** (Decision needed)
**Current state:**
- Token in `sessionStorage` (assumption)
- 24h expiry with 15min warning
- No refresh endpoint (A has none)
- "Keep me logged in" toggle (needs approval)

**Files:** `src/lib/auth/token.ts`, login flow  
**Needed:**
- [ ] Team decision: Is "keep me logged in" acceptable?
- [ ] Token lifetime strategy (24h OK?)
- [ ] Confirm sessionStorage vs localStorage vs cookie
- [ ] A to confirm magic-link format (C-001 2.1)

---

### **Priority 4: Real API Integration** (Blocked on A+D)
**What:** Remove fixtures, wire to real ledger  
**Current:** `src/lib/api/fixtures.ts` (11KB demo data)  
**When ready:**
1. Update API base URL to real ledger
2. Run all 373 tests against live service
3. Verify golden J-1042 settlement still matches exactly
4. Performance test on live (baseline for monitoring)

---

### **Priority 5: CI/CD e2e Wiring** (Blocked on D)
**Current:** `.github/workflows/ci.yml` runs Python + TypeScript quality only  
**Needed:** D to add this step (from `/apps/web/e2e/README.md`):
```yaml
- run: npm ci
  working-directory: apps/web
- run: npm run lint && npm run type-check && npm test && npm run build
  working-directory: apps/web
- run: npx playwright install --with-deps chromium && npm run e2e
  working-directory: apps/web
```

**Once merged:**
- [ ] Verify e2e specs run on every push/PR
- [ ] Add Playwright HTML report to artifacts
- [ ] Monitor flakiness (baseline in nightly runs)

---

## 🎯 WORK REMAINING vs BLOCKERS

| Task | Type | Blocker | Est. Time |
|------|------|---------|-----------|
| Real-device testing | Active | None (optional) | 2-3 hours |
| Codegen swap | Active | A's contract PR | 4-6 hours |
| Session review | Decision | Team | 1 hour |
| Live API integration | Dependent | A + D | 2-3 hours |
| CI/CD wiring | Dependent | D | 0 (D does it) |

**Total unblocked work for C:** ~8-9 hours  
**Total blocked on A/D:** ~6-9 hours  

---

## 🔗 DEPENDENCIES

```
Person C (apps/web)
├─ Blocked on A (contracts/openapi.yaml)
│  ├─ /auth/verify shape
│  ├─ /captures client_request_id
│  ├─ /me/account shape
│  ├─ /settlements/{id} shape
│  └─ Issue density format
├─ Blocked on D (CI/CD + endpoints)
│  ├─ CI e2e wiring
│  ├─ Benchmark response shape
│  ├─ Capacity response shape (keep coarse)
│  └─ Native speaker hi/kn review
└─ Ready now
   ├─ Real-device testing
   └─ Session management review
```

---

## 📌 GOLDEN RULES (SonaSetu Compliance)

Person C enforces in `apps/web`:
- ✅ **No floating-point:** Units always integers (`_mg`, `_ppt`, `_bp`, `_paise`)
- ✅ **No LLM arithmetic:** Frontend never computes fine gold or settlements
- ✅ **J-1042 golden test:** Exact match (91,600 mg fine from 100,000 mg @ 916 ppt)
- ✅ **Data walls:** Jewellers cannot see other jewellers' capacity; agents read-only
- ✅ **Append-only:** Queue never overwrites, signs never queue offline
- ✅ **WCAG compliance:** 0 violations (axe A/AA on every screen)

---

## 📞 HOW TO UNBLOCK

**For A (Contract Lead):**
1. Finalize `contracts/openapi.yaml`
2. Post PR; CC C for type review
3. Merge + configure codegen in C's repo

**For D (Infrastructure Lead):**
1. Review hi/kn strings in `src/lib/i18n/dictionaries.ts`
2. Wire CI job per `/apps/web/e2e/README.md`
3. Post response shapes: benchmark, capacity, verify/credential

**For C (Frontend Lead):**
1. Meanwhile: Real-device testing (can do now)
2. Session security review with team
3. Ready to codegen-swap the moment A's PR lands
4. Ready to wire live APIs the moment D confirms response shapes

---

**Last updated:** 2024-12-14  
**By:** Person D (Team Lead)  
**For:** Person C (Frontend Lead)
