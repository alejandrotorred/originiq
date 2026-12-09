# Benchmark results (generated)

Generated 2026-12-09 22:59 UTC by `uv run python -m app.cli benchmark` (3 runs, median times). Machine: Windows 10, Python 3.13.15. Method: [README.md](README.md). Synthetic demo data only.

## Assisted workflow (measured by the machine)

| Case | Docs / pages | Flags expected | Flags found | Precision | Recall | Corrections made | Decisions left for a person | Unsupported statements | Machine time (s) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 2 / 2 | — | — | 1.00 | 1.00 | 0 | 0 fields, 3 matches, 0 flags | 0 of 6 | 0.12 |
| 2 | 3 / 3 | R003, R004, R006, R008, R009 | R003, R004, R006, R008, R009 | 1.00 | 1.00 | 0 | 0 fields, 5 matches, 7 flags | 0 of 12 | 0.13 |
| 3 | 3 / 4 | R002, R005, R007 | R002, R005, R007 | 1.00 | 1.00 | 1 | 0 fields, 5 matches, 3 flags | 0 of 8 | 0.22 |

- Flags: 8 of 8 expected found, 0 unexpected (precision 1.00, recall 1.00).
- Extraction: 62 of 62 answer-key fields read exactly (100%); 0 wrong value, 0 missed, 0 extra; 4 fields flagged for a person (confidence below 0.8).
- Narrative (template): 0 of 26 statements failed the independent re-check (rate 0.00).
- Loading spreadsheets + 8 PDFs: 0.67 s.

## Manual baseline

Not measured yet. A person must time the same three cases by hand with the protocol in [README.md](README.md); no time-saving claim is made until then.

## Per document (extraction)

| Document | Expected | Exact | Wrong | Missed | Extra | Needs a person |
|---|---|---|---|---|---|---|
| case1_declaration.pdf | 13 | 13 | 0 | 0 | 0 | 0 |
| case1_invoice.pdf | 6 | 6 | 0 | 0 | 0 | 0 |
| case2_certificate.pdf | 6 | 6 | 0 | 0 | 0 | 0 |
| case2_declaration.pdf | 8 | 8 | 0 | 0 | 0 | 3 |
| case2_invoice.pdf | 5 | 5 | 0 | 0 | 0 | 0 |
| case3_bom.pdf | 10 | 10 | 0 | 0 | 0 | 0 |
| case3_declaration.pdf | 8 | 8 | 0 | 0 | 0 | 1 |
| case3_invoice.pdf | 6 | 6 | 0 | 0 | 0 | 0 |
