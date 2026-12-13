# finegold: Pure Python Integer Gold Accounting

A lightweight, deterministic library for precise gold accounting in job-work settlements. All calculations use integer arithmetic with banker's rounding to prevent floating-point errors and systemic bias.

## Philosophy

- **Integer-only**: Weights in milligrams, purity in parts per thousand, percentages in basis points, money in paise.
- **No approximation**: Every result is exact or uses banker's rounding (round-half-even).
- **No LLM arithmetic**: Agents read and draft; code computes. Numbers never come from language models.
- **Deterministic**: Same input always yields same output, across all languages and platforms.

## Golden Test (J-1042)

Every implementation of finegold must pass the golden test with these exact numbers:

```
Issued:          100,000 mg @ 916 ppt →   91,600 mg fine
Piece returned:   95,200 mg @ 916 ppt →   87,203 mg fine
Scrap:             1,500 mg @ 916 ppt →    1,374 mg fine
                  ────────────────────────────────────
Total returned:                            88,577 mg fine
Actual loss:                                3,023 mg
Expected loss (300 bp):                     2,748 mg
Excess:                                       275 mg
Band:                                      BORDERLINE
```

If your implementation doesn't match these numbers exactly, it's wrong.

## Installation

```bash
# If published to PyPI (future)
pip install finegold

# From source
pip install -e packages/finegold/
```

## Quick Start

```python
from finegold import calculate_fine_gold, validate_settlement

# Calculate fine gold from gross and purity
issued_fine_mg = calculate_fine_gold(100000, 916)  # → 91,600 mg
piece_fine_mg = calculate_fine_gold(95200, 916)    # → 87,203 mg
scrap_fine_mg = calculate_fine_gold(1500, 916)     # → 1,374 mg

# Validate a settlement
result = validate_settlement(
    issued_fine_mg=91600,
    piece_fine_mg=87203,
    scrap_fine_mg=1374,
    allowed_wastage_bp=300,  # 300 basis points = 3.00% = 2,748 mg
)

print(result.band)        # → BORDERLINE
print(result.excess_mg)   # → 275 mg
print(result.is_balanced) # → True
```

## Functions

### `calculate_fine_gold(gross_mg: int, purity_ppt: int) → int`

Calculate fine gold from gross weight and purity.

**Formula:** `fine_mg = round_half_even(gross_mg × purity_ppt ÷ 1000)`

**Args:**
- `gross_mg`: Gross weight in integer milligrams (≥ 0)
- `purity_ppt`: Purity in integer parts per thousand, 0-1000 (916 = 22K, 999 = 24K approx)

**Returns:** Fine gold weight in integer milligrams

**Raises:** `ValueError` if inputs are invalid

```python
calculate_fine_gold(100000, 916)   # → 91,600 mg
calculate_fine_gold(95200, 916)    # → 87,203 mg
calculate_fine_gold(1500, 916)     # → 1,374 mg
calculate_fine_gold(50000, 1000)   # → 50,000 mg (pure gold)
```

### `calculate_purity(fine_mg: int, gross_mg: int) → int`

Calculate purity from fine and gross gold weights.

**Formula:** `purity_ppt = round_half_even(fine_mg × 1000 ÷ gross_mg)`

**Args:**
- `fine_mg`: Fine gold weight in integer milligrams (≥ 0)
- `gross_mg`: Gross weight in integer milligrams (> 0, ≥ fine_mg)

**Returns:** Purity in integer parts per thousand (0-1000)

**Raises:** `ValueError` if inputs invalid or inconsistent

```python
calculate_purity(91600, 100000)   # → 916 ppt
calculate_purity(87203, 95200)    # → 916 ppt (rounded from 916.168...)
calculate_purity(50000, 50000)    # → 1000 ppt (pure)
```

### `calculate_wastage_bp(gross_input_mg: int, gross_returned_mg: int) → int`

Calculate wastage in basis points (gross-level).

**Formula:** `wastage_bp = round_half_even((gross_input - gross_returned) × 10000 ÷ gross_input)`

**Args:**
- `gross_input_mg`: Original gross weight in integer milligrams (> 0)
- `gross_returned_mg`: Returned gross weight in integer milligrams (0-gross_input)

**Returns:** Wastage in integer basis points (0-10000)

**Raises:** `ValueError` if inputs invalid

```python
calculate_wastage_bp(100000, 97252)  # → 2,748 bp (3.00% wastage)
calculate_wastage_bp(100000, 100000) # → 0 bp (no wastage)
calculate_wastage_bp(100000, 0)      # → 10,000 bp (100% loss)
```

### `calculate_loss_bp(fine_input_mg: int, fine_returned_mg: int) → int`

Calculate loss in basis points (fine-level).

**Formula:** `loss_bp = round_half_even((fine_input - fine_returned) × 10000 ÷ fine_input)`

**Args:**
- `fine_input_mg`: Original fine gold weight in integer milligrams (> 0)
- `fine_returned_mg`: Returned fine gold weight in integer milligrams (0-fine_input)

**Returns:** Loss in integer basis points

**Raises:** `ValueError` if inputs invalid

```python
calculate_loss_bp(91600, 88577)  # → 330 bp (3.30% loss)
calculate_loss_bp(91600, 91600)  # → 0 bp (no loss)
```

### `validate_settlement(...) → SettlementBalance`

Validate that a settlement balances and determine its band.

**Args:**
- `issued_fine_mg`: Fine gold issued (integer mg, > 0)
- `piece_fine_mg`: Fine gold in returned piece (integer mg, ≥ 0)
- `scrap_fine_mg`: Fine gold in scrap (integer mg, ≥ 0)
- `allowed_wastage_bp`: Allowed wastage in basis points (integer bp, ≥ 0)
- `allowed_wastage_mg`: Optional; allowed wastage in mg. If not provided, calculated as `round_half_even(issued_fine_mg × allowed_wastage_bp ÷ 10000)`

**Returns:** `SettlementBalance` dataclass with:
- `is_balanced`: True if settlement is acceptable
- `issued_fine_mg`: Amount issued
- `returned_fine_mg`: Total returned (piece + scrap)
- `actual_loss_mg`: Actual gold loss
- `expected_loss_mg`: Expected loss (allowed wastage)
- `excess_mg`: Actual loss - expected loss (positive = more loss than allowed)
- `band`: Settlement status band
- `message`: Human-readable explanation

**Band Determination:**
- **NORMAL**: 0 ≤ excess ≤ 50 mg (acceptable within tolerance)
- **BORDERLINE**: 51 ≤ excess ≤ 500 mg (acceptable but requires human review)
- **NEEDS_REVIEW**: excess > 500 mg or excess < 0 (too much loss or gained gold)

**Raises:** `ValueError` if inputs invalid

```python
result = validate_settlement(91600, 87203, 1374, 300)
# → SettlementBalance(
#     is_balanced=True,
#     issued_fine_mg=91600,
#     returned_fine_mg=88577,
#     actual_loss_mg=3023,
#     expected_loss_mg=2748,
#     excess_mg=275,
#     band='BORDERLINE',
#     message='Issued: 91600 mg, Returned: 88577 mg, Loss: 3023 mg...'
# )
```

## Rounding

The `round_half_even` function uses banker's rounding (ISO 80000-1) to minimize systemic bias. This is the standard for fair accounting.

```python
from finegold.rounding import round_half_even

round_half_even(1.5)   # → 2 (1 is odd, so rounds to nearest even: 2)
round_half_even(2.5)   # → 2 (2 is already even)
round_half_even(3.5)   # → 4 (3 is odd, so rounds to nearest even: 4)
```

## Testing

Run the full test suite:

```bash
pytest packages/finegold/tests/
```

The golden test (J-1042) is embedded in `test_core.py::TestValidateSettlement::test_j1042_golden_test`:

```bash
pytest packages/finegold/tests/test_core.py::TestValidateSettlement::test_j1042_golden_test -v
```

## Design Decisions

1. **Integer-only**: No `Decimal` or `float` in the public API. All inputs and outputs are `int`.

2. **Banker's rounding**: Used for fair, unbiased accounting. Minimizes systemic bias compared to always rounding 0.5 up or down.

3. **Separation of purity and loss**: 
   - Wastage (gross level) can hide as "purity decrease."
   - Loss (fine level) cannot hide and must be explained.
   - Both are tracked and computed separately.

4. **Band determination**: Settlements are categorized so that:
   - NORMAL: Routine approvals
   - BORDERLINE: Flagged for review but may be acceptable (design complexity, etc.)
   - NEEDS_REVIEW: Anomalies requiring investigation

5. **No auto-approval**: The library only validates; humans must approve (via API endpoints or agents).

## Contributing

This library is maintained by Person A (Ledger & Integrity Lead). Changes require:
1. All tests pass, including J-1042 golden test
2. No new dependencies
3. Deterministic behavior (no randomness, no network calls)
4. Clear documentation of formulas and rounding

## License

Internal project.
