# Critical Fixes Remaining for SonaSetu

## ✅ COMPLETED (Phase 1)
1. Added LICENSE file (AGPL-3.0)
2. Stripped README false claims (Kalman, Ed25519, Nash, WLS, chi-square, blockchain)
3. Fixed test count (373 → 118)
4. Changed Winner → Participant
5. Added .gitignore

## 🚨 IN PROGRESS (Phase 2 - Backend Golden Rules)

### Fix #1: Settlement Attestation Fraud (CRITICAL)
**File**: `services/ledger/app/routers/settlements.py`

**Changes Needed**:
```python
# 1. Remove attesting_party from SettlementAttestRequest (line 86)
#    Already done - only settlement_option remains

# 2. In attest_settlement function (line 310+), add after line 319:
    # Derive attesting party from JWT role (SECURITY FIX)
    if user.role in ["jeweller_owner", "counter_staff"]:
        attesting_party = "JEWELLER"
    elif user.role == "karigar":
        attesting_party = "KARIGAR"
    else:
        raise HTTPException(
            status_code=403,
            detail=f"Role {user.role} cannot attest settlements"
        )

# 3. Replace line 335 (existing check):
        existing = [a for a in settlement["attestations"] if a["party"] == attesting_party]

# 4. Add BEFORE line 343 (Record attestation):
        # OPTION AGREEMENT ENFORCEMENT
        other_party_attestations = [a for a in settlement["attestations"] if a["party"] != attesting_party]
        if other_party_attestations:
            other_option = other_party_attestations[0]["settlement_option"]
            if request.settlement_option != other_option:
                raise HTTPException(
                    status_code=400,
                    detail=f"Option mismatch: Other party chose {other_option}. Both must agree."
                )

# 5. Update attestation record (line 343):
        attestation = {
            "party": attesting_party,  # from JWT, not request
            "settlement_option": request.settlement_option,
            "timestamp": datetime.utcnow().isoformat(),
            "party_id": str(user.party_id),  # Track who signed
        }

# 6. Update success message (line 357):
            status_msg = f"Settlement locked with {request.settlement_option} (both parties agreed)"
```

### Fix #2: Blind Weighing Not Blind (CRITICAL)
**File**: `services/ledger/app/routers/captures.py`

**Changes Needed**:
```python
# 1. GET /captures/entries/{id} - ADD auth requirement
@router.get("/{entry_id}", response_model=CaptureEntryResponse)
async def get_capture_entry(
    entry_id: UUID,
    user: TokenPayload = Depends(get_current_user),  # ADD THIS
) -> CaptureEntryResponse:
    # Only show user's own reading until both submitted
    # Hide other party's reading until entry locked

# 2. POST /captures/entries/{id}/readings - Tag with party_id
    reading = {
        "value_mg": request.value_mg,
        "timestamp": datetime.utcnow().isoformat(),
        "submitted_by": str(user.party_id),  # ADD THIS
        "party": "JEWELLER" if user.role in ["jeweller_owner", "counter_staff"] else "KARIGAR"
    }

# 3. Compare readings from DIFFERENT parties only
    jeweller_readings = [r for r in readings if r["party"] == "JEWELLER"]
    karigar_readings = [r for r in readings if r["party"] == "KARIGAR"]
    if jeweller_readings and karigar_readings:
        # Use LATEST from each party
        j_latest = jeweller_readings[-1]["value_mg"]
        k_latest = karigar_readings[-1]["value_mg"]
        diff = abs(j_latest - k_latest)
        # Tolerance should be 2mg not 100mg
        if diff <= 2:  # 2× scale resolution
            status = "LOCKED"
```

### Fix #3: History Erasure (CRITICAL)
**File**: `services/ledger/app/routers/captures.py`

**Changes Needed**:
```python
# POST /captures/entries/{id}/reset - ADD auth
@router.post("/{entry_id}/reset")
async def reset_capture_entry(
    entry_id: UUID,
    user: TokenPayload = Depends(get_current_user),  # ADD THIS
):
    # Only jeweller_owner can reset
    if user.role != "jeweller_owner":
        raise HTTPException(403, "Only jeweller owner can reset")
    
    # Don't delete - mark as CANCELLED and preserve history
    entry["status"] = "CANCELLED"
    entry["cancelled_at"] = datetime.utcnow().isoformat()
    entry["cancelled_by"] = str(user.party_id)
    # Keep all readings in history
```

### Fix #4: Settlement Math Wrong (CRITICAL)
**File**: `packages/finegold/finegold/core.py` or settlements endpoint

**Changes Needed**:
```python
# Fix labour calculation:
# WRONG: labour = wastage_allowance_mg * gold_rate_per_g
# RIGHT: labour = rate_per_g * net_weight_g

# Fix wastage margin:
# WRONG: wastage_margin = actual_loss - allowed_loss
# RIGHT: wastage_margin = allowed_loss - actual_loss

# Fix band for savings:
# WRONG: if loss < allowance: NEEDS_REVIEW
# RIGHT: if loss < allowance: ACCEPTABLE (good outcome!)
```

### Fix #5: Mock Data Always J-1042
**File**: `services/ledger/app/routers/settlements.py` line 112

**Changes Needed**:
```python
def mock_get_job_data(job_id: UUID) -> dict:
    # Return different data based on job_id
    # Create 3-4 different examples
    jobs = {
        "J-1042": {...existing data...},
        "J-1043": {...different values...},
        "J-1044": {...different values...},
    }
    job_key = str(job_id)
    if job_key in jobs:
        return jobs[job_key]
    return jobs["J-1042"]  # fallback
```

## 🔧 NEXT PRIORITY (Phase 3 - Frontend Demo)

### Fix #6: Settlement Option Agreement (Frontend)
**File**: `apps/web/src/components/SettlementSign.tsx` or similar

**Changes Needed**:
- When second party arrives to sign, show first party's choice
- Lock radio button to that choice
- Display: "Karigar chose CARRY_FORWARD. Click to agree."
- Remove ability to choose different option

### Fix #7: Demo State Persistence
**File**: `apps/web/src/store/` or state management

**Changes Needed**:
```typescript
// Save to localStorage on every state change
useEffect(() => {
  localStorage.setItem('sonasetu_demo_v1', JSON.stringify(state));
}, [state]);

// Load on mount
useEffect(() => {
  const saved = localStorage.getItem('sonasetu_demo_v1');
  if (saved) setState(JSON.parse(saved));
}, []);
```

### Fix #8: Show Fine Gold Calculation
**File**: Issue entry component

**Changes Needed**:
```typescript
// Calculate and display:
const fineGoldMg = (issuedWeightMg * purityPpt) / 1000;
// Show: "Net: 50.000g @ 916 ppt = 45.800g fine gold"
```

## 📝 TESTING AFTER FIXES

1. Test settlement: Login as jeweller, sign "deduct". Login as karigar, try to sign "carry forward" → should REJECT
2. Test blind weighing: GET /captures/entries/{id} without token → should return 401
3. Test one person both weighings: Same user submit two readings → should still require DIFFERENT parties
4. Test reset: POST /captures/{id}/reset without token → should return 401
5. Test settlement math: Verify labour = rate × net_weight (not wastage × rate)
6. Test savings: Karigar saves metal → should show ACCEPTABLE not NEEDS_REVIEW

## 🎯 PRIORITY ORDER FOR COMPLETION

1. **Settlement attestation** (fraud prevention) - 30 minutes
2. **Capture auth** (blind weighing) - 30 minutes  
3. **Reset auth** (history preservation) - 10 minutes
4. **Settlement math** (correct payments) - 20 minutes
5. **Frontend option lock** (demo fix) - 20 minutes
6. **Demo persistence** (localStorage) - 15 minutes
7. **Show fine gold** (transparency) - 10 minutes

**Total estimated time**: ~2.5 hours

## 🚫 WHAT NOT TO FIX (Out of Scope)

- Kalman filters, Ed25519, Nash equilibrium (remove from README ✅ already done)
- 373 test claims (fixed to 118 ✅ already done)
- Tech4Bharat Winner badge (fixed to Participant ✅ already done)
- WCAG compliance gaps (requires extensive work)
- GST/ITC-04 features (not implemented)
- Auth vulnerabilities (unlimited OTP, CORS) - document as known issues

## 📋 COMMIT MESSAGE TEMPLATE

```
fix: [component] - enforce Golden Rules compliance

CRITICAL SECURITY FIX:
- [Specific vulnerability fixed]
- [What was broken]
- [How it's now enforced]

Golden Rules Impact:
- [Which rule was violated]
- [How this fix restores compliance]

Testing:
- [What was tested]
- [Expected behavior confirmed]
```

---

**STATUS**: Phase 1 complete (documentation). Phase 2 in progress (backend security). Estimated 2.5h remaining for all critical fixes.
