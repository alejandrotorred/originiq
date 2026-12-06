# Benchmark: manual vs assisted on the 3 synthetic cases

**Status (2026-12-06):** assisted side measured ([results.md](results.md), [results.json](results.json)). Manual baseline **not measured yet** — it needs a person with a stopwatch (protocol below). No time-saving claim is made until both sides exist (PRD §10 measurement rule, D-031).

## What is compared

The same three synthetic golden cases (fictional data, `data/demo/`):

| Case | Documents | What a reviewer should find |
|---|---|---|
| 1 Quorvane motor | invoice, declaration (2 pages) | nothing wrong |
| 2 Tessaline guide rail | invoice, certificate, declaration (3 pages) | recorded origin IE = trader's HQ (R003); two manufacturers named (R004); expired declaration (R006); ships from NL but declared VN with no manufacturing site (R008); ambiguous dates to check (R009) |
| 3 Tecvoro power supply | invoice, declaration, BOM (4 pages) | invoice says DE, declaration says China (R002); near part number on the declaration (R005); BOM lines without origin / quantity (R007) |

The answer keys are written down before measuring: `data/demo/documents/expected_fields.json` (58 fields) and `EXPECTED_FLAGS` in `backend/app/services/demo.py` (decision D-027).

## Assisted side (automatic)

```powershell
cd backend; uv run python -m app.cli benchmark
```

The command loads the demo into a temporary workspace inside one database transaction, runs each case the way the demo script does (analyse → scripted correction of "P.R. China" in Case 3 → analyse again → write the summary), then rolls everything back. It repeats this 3 times and keeps the median times. It writes `results.json` and `results.md` here.

| Metric | How it is computed |
|---|---|
| Extraction success | Each extracted field is compared with the answer key on (field, page, normalised value): exact, wrong value (same field and page, different value), missed, extra. "Needs a person" = confidence below 0.80, the same threshold the review screen uses. |
| Flags found | Open flag rule ids per case vs the answer key: precision = correct / found, recall = correct / expected. A rule that fires twice in one case (Case 2: R009 on two dates) counts once. |
| Unsupported-claim rate | Every statement of every case summary is re-checked on its own with `check_draft` against the stored evidence snapshot: cites an id that does not exist, names a country or rule its citations do not contain, or says an origin is established. Rate = failing statements / all statements. |
| Corrections | Human corrections the scripted run needed (Case 3: one). Also counted: decisions the system leaves for a person (fields to review, pending matches, unreviewed flags). |
| Time | Wall-clock seconds the machine spends per case (analysis + summary), median of 3 runs, on the owner's laptop. This is machine time only: it does not include a person reading and deciding. |

## Manual baseline (protocol — to be done by a person)

1. Use a person who has not seen the answer keys. Give them the 8 PDFs (`data/demo/documents/`), `suppliers.csv`, `products.xlsx`, and the checklist below. No OriginIQ.
2. For each case, start a stopwatch. They write down: every origin-relevant statement with its source (file + page), every discrepancy or missing item they find, and their reading of each field in the answer key list (declared origin, ship-from, manufacturer, part number, dates, BOM lines).
3. Stop the stopwatch when they say they are done with the case.
4. Score their sheet against the same answer keys: fields read correctly, discrepancies found (map each to the rule it matches), anything they claimed that no source supports.
5. Then the same person (or a second one) does the cases with OriginIQ, timing from opening the case to finishing their review decisions and opening the report. Record corrections they made.
6. Enter the numbers in the table below, with the date and who did it (no names needed, e.g. "reviewer A").

Checklist for the manual reviewer: For each case, answer: Which countries do the sources give for head office, ship-from, manufacturing site and declared origin? Do the documents agree? Who is the manufacturer? Is each origin document still valid on 2026-12-01? Does every part number match the product? Is anything missing?

| Measure | Manual | Assisted (person + OriginIQ) |
|---|---|---|
| Time per case (min) | not measured | not measured (machine part: see results.md) |
| Answer-key fields read correctly | not measured | 58 / 58 by the machine |
| Discrepancies found (of 8 rule hits) | not measured | 8 / 8 by the machine |
| Unsupported statements | not measured | 0 / 25 in the summaries |
| Corrections made by the person | — | 1 (scripted) |

## Limits (read before quoting any number)

- The extractor and rules were written for these synthetic layouts, and the answer keys describe the same documents. 100% here shows the pipeline does what it was designed to do; it says **nothing** about accuracy on real supplier documents.
- Three cases are far too few for statistics.
- The template summary passes the citation checks by construction (an assertion in the code). The unsupported-claim rate becomes informative only when an LLM is turned on (`LLM_PROVIDER=ollama`); the benchmark then measures it the same way. That run has not been done (no local model installed; laptop RAM).
- Machine times depend on the laptop and are dominated by database round-trips; they are not a time-saving claim.
