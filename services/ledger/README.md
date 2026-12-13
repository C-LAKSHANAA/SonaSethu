# SonaSetu Ledger Service

FastAPI-based ledger service for gold settlement calculations and dual-signature attestation.

**Owner:** Person A (Ledger & Integrity Lead)  
**Team:** Person D owns `app/analytics/` and `app/documents/` routers

## Overview

The ledger service implements append-only settlement proposals using the **finegold** library for all arithmetic. All gold calculations are deterministic (no LLM math) and use integer milligrams, basis points, and paise only.

## Architecture

```
services/ledger/
├── main.py              # FastAPI application entry point
├── app/
│   ├── __init__.py
│   ├── repositories/    # Data interface (from contracts)
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── settlements.py    # POST /settlements/draft, /settlements/{id}/attest
│   │   ├── analytics.py      # (Person D - analytics routes)
│   │   └── documents.py      # (Person D - document generation)
│   └── models.py        # Pydantic models (future)
├── tests/
│   ├── __init__.py
│   ├── conftest.py      # Pytest configuration
│   └── test_settlements.py  # Settlement endpoint tests
└── README.md            # This file
```

## Endpoints Implemented

### `/settlements/draft` (POST)

**Purpose:** Compute settlement proposal using finegold calculations

**Request:**
```json
{
  "job_id": "uuid-string",
  "gold_rate_paise_per_g": 60000
}
```

**Response:**
```json
{
  "id": "uuid",
  "job_id": "uuid",
  "issued_fine_mg": 91600,
  "piece_fine_mg": 87203,
  "scrap_fine_mg": 1374,
  "actual_loss_mg": 3023,
  "actual_loss_bp": 330,
  "allowed_wastage_mg": 2748,
  "allowed_wastage_bp": 300,
  "excess_mg": 275,
  "band": "BORDERLINE",
  "labour_earned_paise": 164400,
  "wastage_margin_mg": 2748,
  "effective_earnings_paise": -13380,
  "gold_rate_paise_per_g": 60000,
  "settlement_status": "DRAFT",
  "created_at": "2026-12-13T..."
}
```

**Calculation Details:**
1. Calculate fine gold for issued, piece, and scrap using `finegold.calculate_fine_gold()`
2. Validate balance using `finegold.validate_settlement()`
3. Determine band: NORMAL (0-50mg excess) | BORDERLINE (51-500mg) | NEEDS_REVIEW (>500mg)
4. Calculate labour earned from wastage allowance value
5. Compute effective earnings after loss

**Guarantees:**
- ✅ All numbers are integers (no floats)
- ✅ Uses only finegold library (no LLM math)
- ✅ J-1042 golden test passes (91600/87203/1374/3023/275/BORDERLINE)
- ✅ Every layer reproduces exact numbers

### `/settlements/{id}/attest` (POST)

**Purpose:** Record party signature on settlement (requires 2 signatures = both parties)

**Request:**
```json
{
  "settlement_option": "KARIGAR_RETURNS_METAL",
  "attesting_party": "JEWELLER"
}
```

**Options:**
- `KARIGAR_RETURNS_METAL` - Karigar returns physical gold
- `DEDUCT_AT_RATE` - Deduct loss from payment
- `HOLD_FOR_REFINER` - Hold for refiner batch
- `CARRY_FORWARD` - Carry forward to next job

**Response:**
```json
{
  "settlement_id": "uuid",
  "status": "ATTESTED",
  "attestations": [
    {
      "party": "JEWELLER",
      "settlement_option": "KARIGAR_RETURNS_METAL",
      "timestamp": "2026-12-13T..."
    }
  ],
  "message": "Attestation recorded from JEWELLER; awaiting KARIGAR"
}
```

**Signatures:**
- DRAFT: Initial proposal
- ATTESTED: One party signed (awaiting other)
- LOCKED: Both parties signed (final)

**Guarantees:**
- ✅ Silence is never consent (nothing auto-approves)
- ✅ Each party signs independently
- ✅ Full audit trail with timestamps
- ✅ Idempotent (same sig twice returns 409)

## Golden Test (J-1042)

**Non-negotiable verification.**

Every settlement proposal must reproduce these exact numbers:

| Number | Value | Reference |
|--------|-------|-----------|
| Issued fine | 91,600 mg | 100,000 mg @ 916 ppt |
| Piece fine | 87,203 mg | 95,200 mg @ 916 ppt |
| Scrap fine | 1,374 mg | 1,500 mg @ 916 ppt |
| Total returned | 88,577 mg | piece + scrap |
| Actual loss | 3,023 mg | issued - returned |
| Allowed (300 bp) | 2,748 mg | 300 ÷ 10000 × 91600 |
| Excess | 275 mg | loss - allowed |
| Band | BORDERLINE | 51-500 mg excess |

**Running the test:**
```bash
pytest services/ledger/tests/test_settlements.py::TestGoldenTest::test_golden_numbers_exact_match -v
```

**Expected output:**
```
✅ J-1042 GOLDEN TEST PASSED - All reference numbers verified
```

## Implementation Notes

### Why finegold?

All gold arithmetic uses the **finegold** library:
- **deterministic**: Same input → same output always
- **integer-only**: milligrams, ppt, basis points, paise (no floats)
- **banker's rounding**: round-half-even minimizes bias
- **tested**: 55 test cases covering all scenarios
- **shared**: Used by all services (agents, analytics, documents)

### Why dual signatures?

- **Jeweller** confirms issued gold and terms
- **Karigar** confirms received gold and loss acceptance
- Both must sign before settlement locked
- **Silence never consent**: Nothing auto-approves

### Why append-only?

- Previous settlements never change (compliance)
- Corrections are new entries (audit trail)
- Hash-chained (future: SHA-256 anchor)
- Ed25519 signatures (future: multi-sig)

## Running Locally

### Setup
```bash
# Install dependencies
pip install -r ../../requirements.txt

# Install finegold from local package
pip install -e ../../packages/finegold/

# Run tests
pytest tests/ -v
```

### Start server
```bash
cd services/ledger
python main.py

# Server at http://localhost:8000
# Docs at http://localhost:8000/docs
```

### Test endpoint
```bash
curl -X POST http://localhost:8000/settlements/draft \
  -H "Content-Type: application/json" \
  -d '{"job_id": "12345678-1234-1234-1234-123456789012", "gold_rate_paise_per_g": 60000}'
```

## Development Roadmap

**Person A (owns rest of ledger):**
- ✅ Settlement draft and attest endpoints
- ⏳ Entry capture and locking (do-kaanta)
- ⏳ Scale bias tracking (kaanta network)
- ⏳ Entry hashing and chaining
- ⏳ Ed25519 signature generation

**Person D (owns analytics & documents):**
- ⏳ Analytics routes (loss benchmarking, pattern detection)
- ⏳ Document generation (challan, receipt, ITC-04)

## Rules & Constraints

**Non-negotiable:**
1. No floating-point arithmetic (integers only)
2. No LLM performs math (finegold library always)
3. J-1042 golden test passes (exact numbers)
4. Append-only ledger (no updates/deletes)
5. Silence never consent (dual signatures required)

**Code standards:**
- FastAPI async/await
- Pydantic models for validation
- Type hints required
- Comprehensive tests
- Person A owns this directory (Person D owns analytics & documents only)

## Testing

**Unit tests:** 
```bash
pytest services/ledger/tests/test_settlements.py -v
```

**Integration tests:**
```bash
pytest services/ledger/tests/ -v --tb=short
```

**Golden test only:**
```bash
pytest services/ledger/tests/test_settlements.py::TestGoldenTest -v
```

## Deployment

**Local:** `python main.py` (development server)  
**Docker:** Use `infra/Dockerfile` (Person D) built from `services/`  
**Production:** FastAPI behind Nginx reverse proxy

## References

- **finegold:** `packages/finegold/README.md`
- **OpenAPI spec:** `contracts/openapi.yaml` (sections /settlements/*)
- **Schema:** `contracts/schema.sql` (ledger_entries, settlements, attestations)
- **Implementation Plan:** Design doc section 9.2-9.3

---

**Last Updated:** December 13, 2026  
**Maintained by:** Person A (Ledger & Integrity Lead)
