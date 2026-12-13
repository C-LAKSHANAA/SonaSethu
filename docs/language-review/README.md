# Hindi and Kannada review (owner: D; plan Task 7)

The words karigars and jewellers read in SonaSetu must sound like their own speech, not like a
translation. B's message catalogues say "DRAFT, needs native-speaker review by Person D"; this is that
review.

## What is in `review.csv`

| Source | Lines | Hindi | Kannada |
|---|---|---|---|
| B: WhatsApp/agent messages (`packages/prompts/sonasetu_prompts/messages/*.yaml`) | 70 | 52 written; **18 missing**, each with D's draft in "suggested hindi" | 47 written; **23 missing** |
| D: PDF labels (`services/ledger/app/documents/labels.py`) | 83 | D's draft | not used (PDFs are English + Hindi) |

The `auto_check` column was filled by `make_sheet.py`. Today it finds no broken `{placeholders}` and no
changed numbers in any existing translation, so the only problems are missing lines and wording.

## Reviewers (two people per language)

- **Who:** native speakers who know the trade. A karigar's family member or a jewellery-shop worker is
  better than a teacher. One Hindi speaker from a North Indian karigar background and one Kannada speaker
  from Bengaluru's jewellery market (Avenue Road / Nagarathpete) is ideal.
- **What to judge:** "Would a karigar say it this way?" Short sentences, the trade's own words (see
  `docs/glossary.md`), and no English unless the trade uses it (J-1042, HUID, UPI).
- **Do not change:**
  - anything in `{braces}`;
  - any digit;
  - job codes like `J-1042`;
  - the meaning of a refusal ("I can't sign for you").
- **Fill in:** `suggested hindi` / `suggested kannada` (only if a change is needed), `reviewer` (your
  name), and `verdict` (`ok` or `change`).
- **Time:** about 90 minutes per language.

## After the review

1. Save the sheet back here as `review.csv` (keep UTF-8).
2. Send B the rows marked `change`, or MISSING rows now filled, from source "B messages". B copies them into
   `hi-IN.yaml` / `kn-IN.yaml`. Those are B's files.
3. D applies the label rows to `labels.py`, then regenerates the golden statement HTML
   (`UPDATE_GOLDEN=1 pytest services/ledger/app/documents -k golden_file`).
4. Rerun `python docs/language-review/make_sheet.py` from the repo root. Every line should then show `ok`.
