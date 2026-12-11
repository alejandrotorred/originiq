# MVP acceptance criteria (AC1–AC9) — evidence

Checked 2026-12-06 at the end of Stage 7. Criteria from [03-prd.md](03-prd.md) §10. "Test" = automated (`cd backend; uv run pytest`), runs in CI.

| # | A reviewer can… | Status | Evidence |
|---|---|---|---|
| AC1 | Open a demo workspace labelled "Demo data" | Pass (no Playwright) | The banner is in the root layout (`frontend/app/layout.tsx`), so every page has it; the report has its own label (`test_report_has_every_required_part`). Screenshots `docs/screenshots/01–10` (retaken 2026-12-11 after the Stage 8.5 redesign). The PRD named a Playwright test; Playwright is not installed (new tool, needs owner approval). |
| AC2 | Upload a supplier/product spreadsheet and ≥2 document types | Pass | `tests/test_imports_api.py` (both seed files through the API); `tests/test_documents_api.py` and `load_demo` (invoice, declaration, certificate, BOM). |
| AC3 | See extracted fields and confirm/correct matches | Pass (API tests + browser checks) | `test_documents_api.py` (confirm / correct / reject a field), `test_cases_api.py` (confirm / reject a match). Checked by hand in the browser in Stages 3–5. No Playwright test (see AC1). |
| AC4 | Open a case for a selected product/supplier | Pass | `test_cases_api.py` (create with supplier + product, workspace checks); `/cases` screen. |
| AC5 | See ≥3 meaningful flags on a seeded case | Pass | `test_golden_cases_yield_exactly_their_expected_flags`: Case 2 has 5 rules (6 flags). The PRD named Case 1, which is the clean case (D-027). |
| AC6 | Open each flag and trace it to source data / document page | Pass | `test_every_flag_traces_to_its_sources`; the report lists every flag's evidence with file, page and excerpt (`test_report_api.py`). |
| AC7 | Read a narrative that cites only supplied evidence, or a deterministic fallback | Pass | `test_narrative.py`, `test_narrative_api.py` (LLM off and a scripted LLM on, hallucination cases); benchmark re-check: 0 of 25 statements unsupported (template). |
| AC8 | Export a report | Pass | `GET /api/v1/workspaces/{ws}/cases/{case}/report` (`?download=true` to save); "Open report" on the case page. `test_report_api.py` checks summary, case facts, claims, evidence, gaps, flags, sources, rules, history and the caveat; escaping and the no-script policy. |
| AC9 | Run automated tests and follow setup docs | Pass | README "Local setup"; on 2026-12-06 a fresh clone (with the Stage 7 changes copied in) was set up with the README steps: `uv sync`, migrations, `init-demo`, 272 backend tests, ruff, `npm ci`, ESLint and `tsc` all passed. CI runs the same checks. |

**Benchmark:** [benchmark/README.md](benchmark/README.md). Assisted side measured; manual baseline waits for a person.
