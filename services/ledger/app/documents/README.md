# services/ledger/app/documents (owner: D)

Bilingual PDFs (English, with Hindi alongside) and ITC-04 CSV for plan Task 4. They are pure functions of the
dataclasses in `models.py`: every gold or money figure arrives computed (fine gold by `packages/finegold`,
settlement amounts by A's engine), and the renderers only lay them out.

| Function | Document |
|---|---|
| `render_receipt_pdf(ReceiptDoc)` | Weighing receipt: job, gross, purity, fine, scale id and last calibration, both signatures with times, entry hash, verify QR |
| `render_statement_pdf(StatementDoc)` | Settlement statement: the J-1042 table (issued, piece, scrap, loss, allowance, excess), labour, rate with source and time, effective earnings, options, signatures, benchmark band |
| `render_challan_pdf(ChallanDoc)` | Job-work delivery challan in 3 copies: serial number (at most 16 characters), date, consigner and consignee with GSTIN, description, HSN, quantity, value, purpose "job work", return-by date |
| `render_dispute_pack_pdf(DisputePackDoc)` | Neutral summary (both numbers and the gap), readings, check-weights, milestones, voice-note transcripts, photos, next steps |
| `render_credential_pdf(CredentialDoc)` | Sona Patra summary with QR to the public check |
| `itc04_csv(jobs)` | ITC-04 data, tables 4 and 5A, quantities in grams (GMS) |

Each document also has an `html_*` function. The HTML is the machine-independent artefact:
`tests/golden/statement_J-1042.html` is compared exactly. After an intended layout change, regenerate it with
`UPDATE_GOLDEN=1` and review the diff.

## Deterministic

- The same input gives the same bytes, across processes (a test runs two fresh Pythons).
- The PDF metadata carries the record's own time, never "now".
- `SOURCE_DATE_EPOCH` is pinned, because font subsets otherwise carry the render time.
- PDF bytes still depend on the installed fonts, so compare PDFs only on one machine or image.

## Sona Patra links

`credential.py`: a token is a random id plus an HMAC (44 URL-safe characters). Only the canonical encoding is
accepted, so base64's spare bits cannot make a second valid token. The stored summary carries its own HMAC
(`seal`), so a changed record shows as not signed. `CREDENTIAL_SECRET` (32+ characters) is required, with no default.

## Running the tests

```bash
pip install -r seed/requirements-dev.txt
python -m pytest services/ledger/app/documents
```

WeasyPrint needs Pango (Linux: `apt install libpango-1.0-0 libpangoft2-1.0-0 fonts-noto-core`). Where it cannot
load (usually Windows), the PDF tests skip with a reason, and the HTML, ITC-04, token and router tests still run.
The Hindi labels are D's draft, to be checked by a native speaker in Task 7.
