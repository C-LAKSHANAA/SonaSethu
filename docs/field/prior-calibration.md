# Shop-prior calibration sheet (owner: D; plan Task 7)

`seed/shop_prior.json` holds the expected-loss table that the benchmark compares every job against (design doc
5.7). Today it is marked `DRAFT_TEAM_ESTIMATE`. Fill this sheet in the interviews (question 2), then update
the JSON.

## Ask for each row

"For a **<technique> <design>** in **22K**, what loss is **normal**? What is the **most** you would accept
before asking questions?"

Write both as percentages. normal ≈ the mean; "most before questions" ≈ the upper edge. The spread is then
about (upper − normal) ÷ 1.6.

| Design | Technique | Weight | Today's draft (mean ± spread) | Jeweller: normal / most | Karigar: normal / most | Agreed |
|---|---|---|---|---|---|---|
| Necklace | handmade | 60–120 g, 22K | 2.50% ± 0.60% (J-1042's row) | | | |
| Necklace | handmade | any | 2.60% ± 0.60% | | | |
| Necklace | cast | any | 2.00% ± 0.50% | | | |
| Chain | handmade | any | 3.20% ± 0.70% | | | |
| Chain | machine | any | 1.20% ± 0.40% | | | |
| Bangle | handmade | any | 2.20% ± 0.50% | | | |
| Bangle | cast | any | 1.80% ± 0.45% | | | |
| Ring | cast | any | 2.00% ± 0.50% | | | |
| Ring | handmade | any | 2.60% ± 0.60% | | | |
| Earrings | handmade | any | 3.00% ± 0.70% | | | |
| Pendant | cast | any | 2.10% ± 0.55% | | | |

Also ask: "Does it change for 18K? For very small pieces under 10 g?" If yes, add a row with that weight
band or karat; the most specific row wins.

## Updating `seed/shop_prior.json` (D)

1. Put the agreed values in `mean_bp` and `sd_bp`: whole basis points, so 2.45% is 245. Keep
   `expected_low_bp` = mean − sd and `expected_high_bp` = mean + sd.
2. Change `status` to `FIELD_CALIBRATED_<date>` and say in `note` how many interviews it came from.
3. In each row's `source`, name the interview (`docs/field/notes/<file>`), never a person.
4. Run `python -m seed.generate` (the seed losses follow the prior), then
   `python -m pytest seed services/ledger/app/analytics`.
5. **Golden J-1042:** the plan fixes J-1042 as BORDERLINE "with the shop prior". With the draft row
   (250 ± 60), 330 bp sits between 310 and 349. If the field values move it to NORMAL or NEEDS_REVIEW, **do
   not quietly change the golden test**. Bring it to the team: either the golden case changes everywhere
   (A, B, C, D) or the J-1042 row keeps its value with a note.
6. A real shop signs its own table at onboarding. This file is only the demo shop's starting point.
