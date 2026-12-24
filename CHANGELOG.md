# CHANGELOG

## 2026-12-05 — Stage 0 planning pack (no code)
- Added role research (11 postings read), competitor benchmark, PRD, architecture, data model, costs, decisions, roadmap, tasks, interview prep.
- Found: owner laptop has 5.8 GB RAM → native PostgreSQL, no Docker, no local LLM by default.
- Found: origin-certificate solicitation already exists in enterprise tools (Thomson Reuters ONESOURCE FTA Management); gap restated as an analyst-level investigation slice.

## 2026-12-05 — Stage 1 foundation
- Repo set up (MIT licence, README, CLAUDE.md, `.env.example`, `.gitignore`).
- Backend: FastAPI app factory, `/api/v1/health` reporting app version and PostgreSQL status, standard JSON error shape, 4 tests, ruff lint/format.
- Frontend: Next.js 16 + TypeScript home page with "Demo data" banner, legal disclaimer and live status card; all UI text in `lib/copy.ts`.
- PostgreSQL 17.12 installed natively (no Docker); app user and database created; passwords only in git-ignored `.env`.
- CI workflow for GitHub Actions; public repo https://github.com/alejandrotorred/originiq, first run green (backend + frontend).
- Health endpoint hides version, environment and DB details outside development.

## 2026-12-05 — Stage 2 data foundation
- Database schema with SQLAlchemy 2 models and the first Alembic migration (13 tables). Enum-like columns use CHECK constraints instead of native PostgreSQL enums.
- Spreadsheet import: CSV (delimiter and encoding detection) and XLSX (read-only, formulas not run); header row detection; 5 MB / 5,000-row limits.
- Import workflow API: upload → suggested column mapping + preview → validation report (errors and warnings with sheet, row, column, value) → commit. Every saved row gets a `source_record` (file, sheet, row, raw values); each commit writes an `audit_log` entry.
- Normalisation helpers: company names (accents, punctuation, legal suffixes), identifiers, countries, HS codes, GTIN check digit.
- Supplier and product search (normalised name, aliases, VAT/DUNS/internal code, MPN/GTIN/SKU) and detail endpoints, scoped by workspace.
- Synthetic seed files with planted problems: `data/demo/suppliers.csv` (10 valid / 3 invalid rows) and `data/demo/products.xlsx` (20 valid / 4 invalid rows).
- Frontend: `/imports` screen (upload, mapping, preview, issues table, save).
- New dependencies: `openpyxl`, `python-multipart` (no Pandas, see D-013).
- Tests: 73 backend tests (normalisation, parsing, validation, full API import against PostgreSQL with per-test rollback).

## 2026-12-05 — Stage 2 hardening (security review)
- Spreadsheet parser: max 200 columns; rows cut to the column limit while reading; blank lines count toward a raw-line limit (no silent truncation); only filled cells stored per row.
- XLSX: zip-bomb check before opening (max 50 MB unpacked, max 1,000 archive members).
- 5 new tests (78 backend tests in total).

## 2026-12-05 — Stage 3 documents
- New dependencies: `pdfplumber` (MIT) to read PDFs; `reportlab` (BSD) dev-only, to generate demo PDFs (D-006).
- Synthetic PDFs for the three golden cases (`data/demo/documents/`, 8 files, one with 2 pages) built by `data/generators/make_demo_pdfs.py`; expected fields in `expected_fields.json`.
- Migration `72d6b40824e8`: `document`, `document_page`, `document_extraction` tables.
- PDF upload: `%PDF-` signature, 10 MB / 50 pages / 50,000 characters per page, password-protected PDFs refused; stored as `data/uploads/<workspace>/<sha256>.pdf`; same file twice returns the existing document; audit-log entry.
- Field extraction (`doc-rules-1`): document number and date, supplier, manufacturer, ship-from country, declared origin, part number, validity dates, BOM lines. Each field keeps page, character span, raw + normalised value, confidence and reason.
- Review API `PATCH /workspaces/{ws}/extractions/{id}` (confirm / correct / reject); corrections are validated by field type and audited with before/after.
- Frontend: `/documents` (upload + list with "needs attention" counts) and `/documents/[id]` review screen with highlighted source text and page tabs.
- Shared route dependencies moved to `app/api/deps.py`.
- Tests: 81 new (159 backend tests in total): golden PDFs give exactly the expected fields, every span points at its raw text, date/country rules, bad PDFs, duplicate upload, path-safe storage, download, workspace isolation, review + audit.

## 2026-12-05 — Stage 3 hardening (security review)
- Extraction patterns no longer backtrack on long lines (ReDoS); spaces are trimmed in Python. Regression test: a 50,000-character line takes well under a second.
- `pdf_guard.py`: limits enforced inside pdfminer — capped zlib unpacking (50 MB per document, all streams and filter chains), LZW/RunLength/CCITT refused, damaged zlib data read as empty, at most 2.5 million drawn characters, 2,000 embedded-object uses and 50 MB of embedded-object content drawn. (Replaced a first version that pre-scanned the file with a regex, which a second review showed could be bypassed.)
- PDF and spreadsheet parsing run in a worker thread so an upload cannot block the server.
- 11 new tests, including bombs after a bare carriage return and behind a filter chain.

## 2026-12-05 — Stage 4 claims & matching
- Migration `d03f70f3fb64`: `entity_match_candidate`, `origin_claim`, `evidence_item`; `source_record` can point at a document field.
- Cases API: list, create (supplier / product checked against the workspace), detail, attach / detach documents (a document belongs to one case), analyse.
- Matching (D-021): names and part numbers in a case's documents → supplier / product candidates with method, score and explained difference. Only exact identifiers are confirmed automatically; confirm / reject is audited and recorded in the case history.
- Claims (D-022): every origin statement from master data and reviewed document fields, with its source and supports / contradicts evidence. No claim type can say the origin is established.
- New extracted field "Manufacturing site" → `manufacturing_country` (D-023); extractor `doc-rules-2`.
- `uv run python -m app.cli load-demo` loads the demo spreadsheets, PDFs and the three golden cases (D-024).
- Document list now shows which case a document belongs to.
- Frontend: `/cases` (list + create) and `/cases/[id]` (origin picture side by side, matches with Confirm / Reject, fields to review first, documents).
- Tests: 25 new (195 backend tests in total): scoring rules, Case 2 side-by-side claims with sources, Case 3 near part number and the correction that creates a conflict, decisions kept on re-analysis, audit, workspace isolation.

## 2026-12-06 — Stage 5 rules & dashboard
- Migration `2d7627497114`: `rule_definition`, `risk_flag`, `flag_evidence`, `review_decision`; `product.origin_country_recorded`.
- Rules R001–R009 (`app/rules`): versioned pure functions over plain case facts, template explanations, thresholds from `rule_definition` (D-025, D-027).
- Analyse now also runs the rules. Flags keep their review status across re-analysis and are marked resolved when a rule stops firing (D-026).
- API: flags inside the case detail, `GET /workspaces/{ws}/flags/{id}`, `POST .../flags/{id}/decision` (accept / dismiss with note / needs info, audited), `GET /workspaces/{ws}/rules`.
- Case dashboard: evidence completeness, data consistency, supplier identity, document freshness, origin statements, each with its inputs and limits. No combined score.
- Frontend: dashboard and expandable flags on `/cases/[id]` (rule + version, why, values used, evidence, decision buttons, history); evidence links open `/documents/[id]?field=…` with the field highlighted; open-flag counts on `/cases`.
- Products: optional "Country of origin (as recorded)" import column; demo `products.xlsx` regenerated with it (PRD-2002 = IE, planted for R003).
- Tests: 29 new (224 backend tests in total): every rule on hand-made facts, the golden answer key for the three demo cases, evidence trace for every flag, decisions kept on re-analysis, threshold from the table, disabled rule, workspace isolation.

## 2026-12-06 — Stage 6 optional LLM narrative
- `app/llm`: one `LLMClient` interface; `NoLLM` (default) and an Ollama adapter using only the standard library (no new dependency); `generate_structured` validates JSON against a Pydantic schema plus extra checks, retries once with the reasons, then gives up.
- Case narrative (`app/services/narrative.py`): evidence pack with citation ids (EV claims, FL open flags, RS rules run); deterministic template; LLM answers rejected for unknown ids, unsupported countries or rule ids, "origin established" wording or a missing caveat; fallback reason stored (D-028).
- Migration `16d24d3a673c`: `narrative` table (append-only, with provider/model/prompt hash/tokens/cost and a snapshot of the cited evidence).
- API: `GET` / `POST /api/v1/workspaces/{ws}/cases/{case}/narrative`. Settings: `LLM_PROVIDER`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `LLM_TIMEOUT_SECONDS`.
- Frontend: "Case summary" panel on the case page: each sentence with clickable citations, "Written without AI" / "Written by AI" label, gaps, caveat, cited evidence with links to the document field or flag.
- Fixed: flag decision history order could flip inside one transaction (flaky test).
- Tests: 35 new (259 backend tests in total).

## 2026-12-06 — Stage 7 report and demo
- Case report (`app/services/report.py`): `GET /api/v1/workspaces/{ws}/cases/{case}/report` returns one self-contained HTML page (summary with citations, case facts, dashboard, flags with evidence and decisions, statements with supports/contradicts, gaps, sources, rules + versions, case history, reviewer caveat). `?download=true` saves it. Escaped output plus a no-script Content-Security-Policy (D-029). Print → Save as PDF for a PDF; no new dependency.
- Demo reset: `POST /api/v1/workspaces/{ws}/demo/reset`, `cli reset-demo`, and a "Reset demo data" card on the home page. Wipes and reloads a demo workspace, analyses the 3 cases, keeps the audit log, refuses non-demo workspaces (D-030).
- Benchmark: `cli benchmark` runs the demo flow in a rolled-back transaction (3 runs) and writes `docs/benchmark/results.md` / `.json`: 8/8 expected rule hits, 58/58 answer-key fields, 0/25 unsupported summary statements, 1 scripted correction. Manual baseline protocol written; not measured (D-031).
- Docs: five-minute demo script, AC1–AC9 evidence (`docs/acceptance.md`), screenshots in `docs/screenshots/`.
- Frontend: "Open report" / "Download report (HTML)" on the case page; reset card on the home page.
- Case event timestamps are set in Python, so the stale-summary check is right inside one transaction.
- The flag answer key moved to `services/demo.py` (`EXPECTED_FLAGS`), shared by tests, reset and benchmark.
- Tests: 13 new (272 backend tests in total): report content, escaping, CSP, download name, stale summary, workspace isolation; reset (known flags, wipes changes, keeps audit log, refuses non-demo, other workspaces untouched); benchmark end to end.

## 2026-12-06 — Stage 8 (part 1): ready to deploy, nothing deployed yet
- Sign-in with a shared access code and signed, expiring session tokens; every route except health and sign-in needs it when `ACCESS_CODE` is set; frontend sign-in form and sign-out; report and PDF downloads fetched with the token (D-032).
- Production settings check: any `APP_ENV` other than development refuses to start without access code, session secret, rate limits and a real CORS origin; API docs hidden outside development.
- Rate limits per client address (sign-in 10/min, heavy 20/min, other 300/min) with 429 + `Retry-After` (D-033).
- JSON request logs with request ids, route templates and durations; unhandled errors answered as `internal_error` with the request id; basic security headers (D-034).
- PDF parsing in a separate process with a 20 s timeout, a memory cap on Linux/macOS and at most 2 at once (D-035).
- Case report carries its no-script CSP as a `<meta>` tag as well.
- Tests: 62 new backend tests (sign-in, tokens, production guard, rate limits, logging, child process).

## 2026-12-06 — Stage 8 security review follow-up
- Rate limits count IPv6 clients per /64 block, so one network cannot get a fresh limit per address.
- Wrong access codes log a warning. A shared pause across all clients was added, then removed after a second review: it let anyone lock everyone out and added little given the long random code.
- Production now requires an access code that looks generated: 16+ characters, 10+ different, mixing at least two of lowercase / uppercase / digits / other.
- New backend tests for /64 grouping, the code-length rule, "wrong codes never block the right one" and the warning log.


## 2026-12-06 — CI actions on Node 24
- GitHub Actions bumped to releases that run on Node 24: `actions/checkout@v7`, `actions/setup-node@v7`, `astral-sh/setup-uv@v10.4.2` (setup-uv no longer publishes major tags like `@v10`, so it is pinned to an exact release) (Node 20 action runtime is deprecated).
- Frontend CI job runs on Node 24 (was 22).

## 2026-12-06 — Stage 8 (part 2) prep: ready-to-run start, deploy guide
- `python -m app.cli prestart`: refuses unsafe production settings, runs `alembic upgrade head`, loads the demo data (keeps existing items) (D-036).
- `backend/scripts/start.sh`: `prestart`, then uvicorn on `$PORT` with `--proxy-headers --forwarded-allow-ips` and `--no-access-log`.
- `docs/deploy.md`: free-tier comparison (checked 2026-12-06, with sources), proposed Render + Neon + Vercel (D-037), env vars, post-deploy checks, backups, uptime and known limits.
- Interview prep status brought up to date; new answer on the production start.
- Tests: 4 new (`tests/test_cli.py`).

## 2026-12-07 — Stage 8 (part 2): Render Blueprint, not deployed yet
- Owner accepted Render + Neon + Vercel (D-037).
- `render.yaml`: free web service from `backend/`, `uv sync --no-dev --frozen`, `sh scripts/start.sh`, health check `/api/v1/health`, Python 3.13.15; secrets asked in Render's dashboard or generated by Render (D-038).
- `docs/deploy.md` §0: step-by-step for the owner (Neon → access code → Render Blueprint → checks → Vercel → CORS → end-to-end check).
- Successful `/health` requests are not logged.
- Tests: 5 new (`tests/test_render_blueprint.py`, health logging).

## 2026-12-07 — Fix: forged X-Forwarded-For could skip rate limits on Render
- `render.yaml` trusted forwarded addresses from any peer (`"*"`). uvicorn then uses the left-most X-Forwarded-For entry, which a visitor can set, so each request could claim a new address and get fresh rate limits. Now only private ranges (Render's internal load balancer) are trusted, and uvicorn takes the address the proxy added (D-038). Found by an automated security review before any deploy.
- `docs/deploy.md` §3: a post-deploy check that forged addresses still hit 429 and that real visitors are not lumped together.
- Tests: 3 new (no `"*"`; forged left entry ignored; header from a public peer ignored).

## 2026-12-07 — Spanish screens (EN | ES switch)
- Every screen's own text in Spanish as well as English (`frontend/lib/copy.ts`), with an `EN | ES` switch in the top-right corner of the demo banner. The choice is remembered in the browser and sets `<html lang>` (D-039).
- New: `lib/i18n.ts` (`useT`, `useLocale`, `setLocale`), `components/LanguageSwitch.tsx`, `components/Text.tsx` (for server pages).
- Not translated yet: text made by the backend (flag titles, extraction notes, summary sentences, report, error messages).
- Checks: lint, `tsc --noEmit` (also proves both languages have the same keys), production build; browser check of home, case and document screens in both languages, reload keeps the choice, phone width.

## 2026-12-07 — Simpler navigation, "Today" work list, "How it works" guide
- Menu bar on every page (Today, Cases, Documents, Import data, How it works) with the current page highlighted; EN | ES switch moved into it.
- Home page is now "Today": four counters and a work list where each case shows its one next step; documents with fields to check are listed below; the four-step work flow links to each screen; system status and demo reset folded away.
- Backend: `GET /workspaces/{ws}/overview` (`services/overview.py`) with tests (3 new; 365 pass in total).
- New `/guide` page: who uses OriginIQ, where the data comes from, a normal day in six steps, an example, what it does not do, and a short glossary. All new text in English and Spanish.

## 2026-12-07 — Spanish flag texts (backend text, part 1)
- Rules return messages (key + values) instead of finished English; new `app/i18n` module with English and Spanish templates and Spanish rule names, descriptions and actions (D-041).
- Migration `5b1e0c7a9d21`: nullable `title_msg`, `explanation_msg` (risk_flag) and `note_msg` (flag_evidence). The English text columns are unchanged.
- Case, flag and rule endpoints answer in the `Accept-Language` language (`en` default, `es`). The frontend sends the EN | ES choice and reloads the case screen when it changes.
- Tests: 18 new (catalog parity, rendering, language choice, Spanish flags API, old rows stay English); 383 backend tests pass.

## 2026-12-07 — Spanish backend text, part 2
- Extraction notes, the template case summary, the printable report, place labels and API error messages follow the EN | ES switch (D-041).
- Migration `8c4f2d6e1a37`: nullable `confidence_reason_msg` (document_extraction) and `content_msg` (narrative).
- Report wording moved from `services/report.py` into the message catalog (`rep.` keys); English output unchanged.
- Error handlers translate the message by its English text (`err.` templates); error codes never change.
- Frontend: document and summary screens reload when the language changes.
- Tests: 9 new; 392 backend tests pass.

## 2026-12-07 — Stage 9.1–9.2: document checklist and chase list
- Plan for small teams without enterprise trade systems: `docs/07-daily-use-and-small-teams.md` (D-042).
- New `document_requirement` table: what a person needs from each supplier (optionally per product). One row per supplier + product + type, enforced by the database.
- Checklist: each required document is expired, missing, due soon (60 days or less), without an end date, or OK, from the "valid until" date read from the PDF (or the reviewer's correction). Shows when a date was not checked by a person.
- Chase list: one email draft per supplier (EN/ES, fixed templates, workspace data only). The app never sends email; "I sent it: mark as asked" records the date (audited).
- API: `GET /checklist`, `POST/DELETE /requirements`, `GET /chase`, `POST /chase/{supplier}/requested`; Today overview includes the checklist counts.
- Frontend: `/checklist` page, menu link, Today card, guide step; all text in EN and ES.
- Demo: 7 checklist items. Fix: wide tables no longer make pages wider than a phone screen.
- Tests: 12 new; 404 backend tests pass.

## 2026-12-08 — Stage 9.4: Excel round trip
- The person's Excel stays the master copy (D-044). Importing the same file again is no longer refused: each row is new, changed (field by field) or unchanged; saved codes missing from the file are listed and never deleted; an empty cell never erases a saved value.
- Saving updates only the changed fields, points the record at its newest spreadsheet row and writes an audit entry per record (`supplier.update_from_import` / `product.update_from_import`) with before and after.
- `GET /imports/{id}/corrected`: a copy of the uploaded file with country codes and codes in capitals written back (yellow), errors (red) and warnings (orange) marked, a note on each cell and an "OriginIQ" sheet listing everything. Formulas are never overwritten; values are written as text. CSV files come back as .xlsx. Limit: 250,000 cells, counted on every sheet before the workbook is loaded (security review follow-up).
- Migration `a7d3e5f20b18`: `import_batch.original_file` (the upload, loaded only when needed).
- Import issues are stored as messages, so they show in English or Spanish.
- Frontend: change preview, counts, "not in this file" note, "Download corrected file" card, field labels in Spanish.
- Small-team ideas saved for later in `docs/07-daily-use-and-small-teams.md`.
- Tests: 11 new; 415 backend tests pass.

## 2026-12-08 — Practice case for the owner
- New fictional practice case in `data/practice/` (built by `data/generators/make_practice_files.py`): supplier CSV and product XLSX with planted problems, plus invoice, declaration and certificate PDFs. Story: a Portuguese distributor sells a hose made in Turkey; the ERP recorded the distributor's country as the origin.
- Spanish step-by-step guide `docs/practice/guia-practica.md` (import → corrected file → documents → case → flags → Excel round trip → decision → report → checklist) and answer key `docs/practice/soluciones.md`.
- Test `backend/tests/test_practice_case.py` (3 tests) walks the guide: import counts, corrected supplier file round trip, flags R003 + R005 + R009 → R005 only, checklist "due soon" and "missing".

## 2026-12-09 — Practice session 1 (owner as analyst)
- The owner worked the practice case end to end (import → corrected file → documents → case → flags → Excel round trip → decision → report → checklist → interview questions). Log: `docs/practice/log-2026-12-09.md`; English model answers: `docs/practice/interview-answers-en.md`.
- Nine improvements found and listed in `TASKS.md` (import note suggestions, flag decision feedback, second PDF upload, report v2, checklist screen, "needs info" flags in the supplier email, "waiting for supplier" on Today). No code changed.

## 2026-12-09 — Review proposal 1: rule R010
- Critical review of UI, trade compliance rules and design saved in `docs/revision-2026-12-09.md` (12 proposals).
- New rule R010 "Recorded origin not backed by any document" (high): the origin in the product data is declared by none of the case's documents. Quiet when R003 fires, through a helper both rules share (D-045). Texts in EN and ES.
- Golden flags unchanged (Case 1 none; Case 2 R003, R004, R006, R008, R009; Case 3 R002, R005, R007; practice R003, R005, R009).
- Tests: 5 new; 425 backend tests pass.

## 2026-12-09 — Review proposal 7: decision snapshot and reason for "resolved"
- Every flag decision now saves what the person saw (rule version, values, evidence) in `review_decision.payload` (D-046).
- On re-analysis, a decided flag whose values or rule version changed goes back to "Not reviewed", with a "Reopened by the system" line (and the old values) in its history and in the report. Values that change only with time (R006 check date and age) do not reopen it.
- Resolved flags say why: data changed, document removed, rule switched off, or rule changed. New column `risk_flag.resolved_reason` (migration `c4e8a1f6b237`). Shown on the flag card and in the report. Texts in EN and ES.
- Tests: 6 new (one updated); 431 backend tests pass.

## 2026-12-09 — Review proposal 8: analyst's conclusion
- New "Analyst's conclusion" block on the case screen and in the report: country, kind of origin (non-preferential / preferential + agreement), evidence chosen from the case's statements, valid until, note, who and when (D-047). Always shown as the person's conclusion, never the system's.
- Saved as an append-only `establish_origin` review decision on the case (new target "case", migration `d9b2f47a0c15`); the evidence is copied, and later analyses mark any piece that is no longer in the case. A note is required when high flags are open or no chosen evidence states the country.
- Report: conclusion section, earlier conclusions, and gaps for a missing, expired or weakened conclusion. History shows "Analyst's conclusion recorded" and (from #7) "Flag reopened". Texts in EN and ES.
- Tests: 12 new (one updated); 443 backend tests pass. Browser: panel and its client-side checks seen on Case 2 (nothing saved).

## 2026-12-09 — Review proposal 3: preferential vs non-preferential origin
- Each declared origin now says which kind it is: non-preferential, preferential (with the agreement the document names) or "kind not stated" (D-048). The kind comes only from printed words: "Preferential origin:", "Non-preferential origin:", "Origin type:", "Agreement:" (extractor `doc-rules-3`; new columns `origin_claim.origin_kind` and `preference_agreement`, migration `e5a7c3d91f20`).
- Only statements of the same kind are compared: a preferential "EU" next to a "made in DE" is no longer a conflict. R002, R003, R008 and R010 are now version 2 (decided flags of these rules reopen once on the next analysis, as D-046 intends).
- "EU" is accepted only as preferential origin: in extraction, in reviewer corrections and in the analyst's conclusion. A conclusion's evidence must be of the same kind.
- Shown on the case page, dashboard, report and case summary, in EN and ES.
- Tests: 19 new (one updated); 462 backend tests pass. Browser: a synthetic check case (EU preferential + DE invoice) in EN and ES, document screen, report and summary.

## 2026-12-09 — Review proposal 2: rule R011, made in one country, declared as another
- New rule R011 (medium): a document names a manufacturing site in one country while the documents declare origin in another, and no site is in the declared country (D-049). The text says it can be correct, must be explained, and that OriginIQ does not decide. EN and ES.
- Leaves out your product data (R003 / R010), preferential statements (D-048) and conflicting declarations (R002).
- No demo case changes. Tests: 6 new (one updated); 468 backend tests pass. Browser: synthetic check case "D-049 check" shows R011 next to R003.

## 2026-12-09 — Review proposal 6: flags that rest on an unconfirmed reading say so
- A flag whose evidence includes a document reading that is still unchecked and below the R009 confidence threshold now says so: a yellow box on the flag card with the reading and a "check this reading" link, an "Unconfirmed reading" tag on the title line, and a line in the report (D-050). EN and ES.
- The flag itself is unchanged (same severity, text and inputs); confirming the reading removes the note and keeps any decision. New column `risk_flag.unconfirmed_readings` (migration `f2b6d8e4a913`).
- Demo Case 2: R006 "expired on 2025-05-09" now names "09/05/2025" (valid to, confidence 0.70). The golden answer key does not change.
- Tests: 10 new; 478 backend tests pass; lint, types, production build. Browser: Case 2 flag card in EN and ES, link to the highlighted field, report.

## 2026-12-09 — Review proposal 5: validity against the invoice date, age limit per type
- R006 is now version 2 (D-051). It first checks that the declarations' validity periods cover the invoice dates in the case ("<file> does not cover the invoice of <date>"); an old declaration is not blamed when another document in the case covers the date. Then expiry on the check date, as before. The age limit now applies only to documents that print no end date, and differs by type (12 months for certificates, 24 for declarations; both in the rule table).
- "Valid from" is now used, so R009 also watches it. The document freshness box has a new state, "does not cover an invoice date", and says invoice dates stand in for import dates. EN and ES.
- Demo Case 2: R006 now says the declaration does not cover the invoice of 2026-11-02; Case 2 has 7 open flags (a third R009 for "valid from"). The answer key (rules per case) does not change. Decided R006 flags reopen once.
- Fixed: a flag that rested on an unconfirmed reading of a field with no label would have failed to load (D-050).
- Tests: 10 new, 8 updated; 488 backend tests pass; lint, types, production build; benchmark re-run (precision and recall still 1.00). Browser: Case 2 in EN, Spanish texts through the API.

## 2026-12-09 — Review proposal 4: declarations that list several products
- In a document that prints two or more different part numbers, each origin line (declared origin, manufacturing site) now belongs to the part number printed above it (D-052, `app/services/product_scope.py`). Only lines under the case product's part number (same identifier, or a match a person confirmed) become case data; lines about other part numbers are set aside: no claims, not "fields to review", not shown to the rules, so no false R002 / R011 and no R005 / R009 for every other product on the list. Lines before the first part number still count for the whole document.
- The case page and the report list the set-aside lines ("Lines about other products (not used)", with the part number and a link to the document). Other products' part numbers no longer show as "No match found". EN and ES.
- Demo Case 1: `case1_declaration.pdf` is now a long-term declaration for three products (QC-BL60-24 Germany, QC-FN12-05 China, QC-HX220-48 Czechia). Case 1 still has no flags; the answer key and the extraction key were updated (13 fields).
- Tests: 11 new, 2 updated; 499 backend tests pass; lint, types, production build; benchmark re-run (precision and recall still 1.00, extraction exact). Browser: a check case "D-052 check: declaration lists three products (Claude test)" in EN and ES, and its report.

## 2026-12-10 — Stage 8.5 design steps 2–3
- Design direction chosen: "Ledger" with the "Who says what" grid (D-053, `docs/design/02-direction.md`).
- Design system: colour, type, spacing and shape tokens at the top of `frontend/app/globals.css`; shared parts (buttons, cards, pills, tables, forms, tabs, alerts, empty state, page header) rewritten on the tokens, so every screen takes the new look. Old class names kept.
- Inter font self-hosted with `next/font` (no new package; no request to Google from the browser).
- `frontend/components/ui.tsx`: `Badge`, `Card`, `PageHeader`, `EmptyState`, `SEVERITY_TONE`; two copies of the severity → pill map replaced by `SEVERITY_TONE`.
- Checked: lint, TypeScript, production build; Today, case and document review screens viewed in the browser. Notes in `docs/design/03-system.md`.

## 2026-12-10 — Stage 8.5 design step 4: home page
- Welcome block above Today: what OriginIQ is, three points (reads the documents, finds conflicts, you decide), who it is for, "Open the demo case" and "How it works". It can be hidden ("Hide this introduction") and brought back ("What is OriginIQ?"); the choice is kept in the browser. EN + ES.
- `GET /overview` returns `demo_case_id` (demo Case 2, or null when the demo is not loaded); without it the button opens the case list.
- Today now starts with the shared `PageHeader`.
- Checked: 499 backend tests, ruff, lint, TypeScript, production build; browser at 800 px and 1280 px, hide/show after reload, Spanish.

## 2026-12-10 — Stage 8.5 design step 5: navigation
- Menu in three groups, Work (Today, Checklist, Cases) · Data (Documents, Import data) · Help (How it works), split by thin lines; group names are read out by screen readers.
- Below 900 px the menu folds behind a "Menu" button (`aria-expanded`); it closes on Escape and when a page is picked. Fixes the menu taking two or three rows on a phone.
- Breadcrumbs on the case and document pages ("Cases / Case 2", "Documents / file.pdf") replace the "← Cases" / "← Documents" links; a document that belongs to a case links to it; the browser tab names the case or the file.
- Titles no longer break in the middle of a word.
- Checked: lint, TypeScript, production build; browser at 375, 920 and 1280 px, EN + ES, phone menu open/close.

## 2026-12-10 — Stage 8.5 design step 6, part 1: case page
- Case header with Analyse again / Open report / Download report; a "Next step" box driven by the new `next_step` field on the case detail (same rule as Today; new test checks they agree).
- Sections in tabs: Flags · Who says what · Summary · Names and fields · Conclusion; side column with the documents and "Case at a glance". Phone page height about 2,900 px (was 8,200).
- "Who says what" grid replaces the origin picture: one row per question, one column per source, conflicts in red with the word "Conflict".
- Practice fixes: a flag decision now says "Saved", clears the note and shows the current decision; the same decision again needs a new note, a different one asks first. Report buttons also under the summary.
- Checked: 500 backend tests, ruff, lint, TypeScript, production build; browser at 375 and 1280 px, EN + ES; flag feedback, the confirm step and "Go to flag" tried on a "(Claude test)" case.

## 2026-12-10 — Stage 8.5 design step 6, part 2: modern finish, Cases, Documents, Checklist
- Modern finish of the design system (owner request): depth instead of borders, radius by level, Inter alternates, 36 px controls with a soft focus ring, a brand mark next to the name, short fades only in answer to an action (turned off with reduced motion).
- Cases: "New case" in the header, search by case / supplier / product, flags as badges by severity, empty state.
- Documents: upload box at the top; fixed the second upload stuck on "Uploading…" (form reset before navigating); "Upload another document" on the review page.
- Checklist: "Add a document you need" at the top; after adding, "Added: … Status now: …" and the new row is highlighted; supplier filter.
- Checked: lint, TypeScript, production build; browser at 375 and 1280 px (no sideways scroll on Cases, Documents, Checklist); upload + Back tested with an existing demo PDF (no new document); one checklist item added and removed again.

## 2026-12-10 — Stage 8.5 design step 6, part 3: Today
- Counters are links (cases, flags, fields, master data); the open-flags counter shows the mix by severity ("1 High · 8 Medium · …").
- Two columns: the work list on the left, split into "To do" and "Ready for the file"; supplier documents and documents to check on the right.
- Each row says how much is left ("19 fields and 5 name matches to check", "2 of 5 open flags without a decision") instead of the same sentence on every row; its button names the step and opens the right case tab (`#names`, `#flags`, `#summary`).
- Documents to check are grouped under their case (two files called `case1_declaration.pdf` are no longer ambiguous); long file names are shortened with the full name on hover.
- "How the work flows" is now a compact card under the work list instead of a full-width row; "nine rules" removed from the analyse hint (there are eleven).
- Checked: lint, TypeScript, production build; browser at 375 and 1280 px, EN + ES, no sideways scroll; the row button opened Case 2 on "Names and fields". No backend change, so no new backend tests (the frontend has no test runner).

## 2026-12-10 — Stage 8.5 design step 6, part 4: document review
- Breadcrumbs name the case ("Cases / Case 2 / file.pdf"); "Back to the case" in the header opens its Names and fields tab. Backend: the document detail now returns `case_title` (new test).
- Progress bar "3 of 6 fields checked" with "Next field to check"; when all are done, a short message (in a case: go back and analyse again).
- Fields open one at a time: only the open field shows the text found, page, confidence and Confirm / Correct / Reject, so the list is no longer a wall of buttons. After a decision the next unchecked field opens and its text is highlighted on the page.
- Confidence as a word ("High", "Low: check closely") with the score and the reason next to it; unchecked low-confidence fields carry a "Low confidence" badge in the list.
- Fields open with a real button (keyboard and screen readers), not a clickable table row.
- Checked: 501 backend tests pass (1 skipped), ruff, lint, TypeScript, production build; browser at 375 and 1280 px, EN + ES, no sideways scroll; one field confirmed on the "D-048 check (Claude test)" invoice (next field opened, 1 of 6), Correct opened and cancelled. Demo cases 1–3 and the practice case were not changed.

## 2026-12-10 — Stage 8.5 design step 6, part 5: Import data
- A step bar shows the four steps before you start (Upload the file → Match columns → Check rows → Save), with done steps ticked and the current one marked (`aria-current="step"`).
- Upload: the same dashed file box as Documents; "What does the file contain?" as two choices with a one-line description each.
- Match columns: the file name, sheet and row count as a chip, a line saying whether every required field has a column (rows still missing one are marked), and the first rows folded under "First rows as read from the file".
- Check rows: counters instead of a list of numbers (new, changed, unchanged, errors, warnings), errors and warnings with the same badges as flags.
- Saved: a success card with "Go to Documents" (the next step of the work) and "Import another file".
- Checked: lint, TypeScript, production build; browser at 375 and 1280 px, EN + ES, no sideways scroll; the demo `suppliers.csv` uploaded and checked (10 unchanged, 3 errors, 8 warnings) but **not saved**, so no supplier data changed. Uploading left one unsaved import record in the database, as every upload does. No backend change.

## 2026-12-10 — Stage 8.5 design step 6, part 6: How it works
- "In one picture": what comes in (company lists, supplier PDFs) → OriginIQ compares → you decide, as boxes with arrows (arrows point down on a phone and are hidden from screen readers).
- "On this page" links to each section.
- "A normal day" steps each link to their screen (Today, Checklist, Import data, Documents, Cases); the two source cards link to Import data and Documents.
- Fixed the rule count in "Investigate the case": eleven rules, not nine (EN + ES).
- Checked: lint, TypeScript, production build; browser at 375 and 1280 px, EN + ES, no sideways scroll. No backend change.

## 2026-12-10 — Stage 8.5 design step 6, part 7: case → checklist link
- Case page side column: a "Supplier paperwork" card with "Open the checklist for this supplier" (only when the case has a supplier).
- Checklist reads `?supplier=<id>` from the address: the counters, the email drafts and the table show that supplier only, a line says so with "Show all suppliers", and the "Add a document you need" form starts on that supplier. Changing the table's supplier filter updates the address, so Back and shared links keep the view.
- A supplier with nothing on the list yet gets "No documents are required from … yet" and still shows as chosen in the filter.
- Checked: lint, TypeScript, production build; browser at 1280 and 375 px, EN + ES, no sideways scroll; Case 2 → Tessaline only (2 of 10 documents, its draft, counters 1 expired + 1 no end date); "Show all suppliers" back to all 10; Brask & Ode (no requirements) message and pre-filled form, nothing added. No backend change.

## 2026-12-10 — Stage 8.5 design step 6, part 8: case period, archive and delete (D-054, D-055)
- **Period (D-054):** a case can have a start and end date (migration `b3d7e9a1c524`). Set it when creating the case or with "Set period" / "Change" under the case title; "Use the invoice dates" fills in the earliest and latest invoice date of the case (offered, never applied by itself). The label is written from the dates: "2026", "Q1 2026" ("T1 2026" in Spanish) or "1 Jan 2026 – 15 Apr 2026". Every change is a case event and an audit entry with before and after. Both dates or neither; the end may not come before the start (EN/ES errors).
- Cases list: period under the title, a period filter by year ("No period" too), search also matches the period. Today shows the period next to the case title.
- **Archive (D-055):** "Archive case" in a new "Archive or delete" card on the case page. An archived case is hidden from Today (its documents to check too) and from the Cases list; "Show archived" brings it back with an "Archived" badge; the case page says who archived it and when, with Restore. Audited.
- **Delete (D-055):** only for a case with no review decisions (flag decisions or a conclusion); otherwise the API refuses (`case_has_decisions`, 409) and the card says to archive. The person types the case title to confirm. Documents are detached and stay in Documents; the audit entry keeps the title, supplier, product, period and detached documents.
- Tests: 11 new (`tests/test_case_period_archive.py`); 512 backend tests pass (1 skipped), ruff, lint, TypeScript, production build.
- Browser check (built app on :3011/:8011): a throwaway case "Claude test: period and archive" created with Q1 2026, changed to 1 Jan – 15 Apr 2026, archived (hidden from the list, shown with "Show archived" and the badge), then deleted in Spanish by typing its title. Case 2's period editor offered "2 nov 2026" from its invoice (not saved). The practice case shows "cannot be deleted" (it has decisions). Phone width 375 px: no sideways scroll. Demo and practice cases were not changed.

## 2026-12-10 — Security fix: a case with decisions can never be deleted, even in a race (D-055)
- Found by the automated security review of `db76b14`: the delete checked for review decisions, then deleted the case. A decision written between the two would have been removed with the case (`ON DELETE CASCADE`).
- `review_decision.case_id` is now `ON DELETE RESTRICT` (migration `c8e2f4a6b913`), so the database refuses that delete; the service rolls back and answers `case_has_decisions` (409). The demo reset deletes decisions before cases.
- Tests: a race test (the app's check is skipped, the database still refuses; the case, its documents and the decision stay, no delete audit row). The new tests now count audit rows of their own workspace only, because the dev database keeps audit rows from browser checks. 513 backend tests pass (1 skipped), ruff.

## 2026-12-11 — Stage 8.5 design step 7: accessibility and fit check
- Measured every colour pair of the design system (WCAG 2.1): body and secondary text 5.4–16.6 : 1, badges 5.4–7.4 : 1, white on the blue button 8.4 : 1. Form field edges were 1.5 : 1; new `--line-input` (#878e9b, 3.3 : 1) for inputs, selects and text boxes.
- In-page audit on Today, Cases, Case 2, Checklist, Documents, a document review, Import data and How it works, in EN and ES, at 1024/1280 px and 375 px: text contrast, sideways scroll, controls without a name. Only problem: Import data was 399 px wide on a 375 px phone (grid column and fieldset could not shrink); fixed.
- Browser tab titles now follow the language on fixed pages (they stayed in English); case and document pages already name the case or file.
- Keyboard: new "Skip to content" link (EN/ES) on every page; Escape in the phone menu now puts focus back on the Menu button; case tabs (arrow keys) and the focus ring checked.
- Home: the "demo cases not loaded" hint no longer flashes before the overview arrives.
- New screenshots `docs/screenshots/01–10` (headless Edge, demo data); old 03/04 replaced; README image and demo script updated to the new screens and numbers (513 tests, 62 answer-key fields).
- Checked: 513 backend tests pass (1 skipped), ruff; frontend lint, TypeScript, production build. Not covered: a real screen reader and the printable report (own plan).

## 2026-12-11 — Today: "Waiting for an answer" (D-056)
- Fixed the practice bug where Today said "Ready — export the report" while a flag waited for the supplier. New next step `waiting_for_info` between "Review the flags" and "Ready", used by Today and the case page alike.
- Today: new group "Waiting for an answer" with "Waiting for <supplier>: R005 — asked on 9 Dec 2026." and an "Open the flags" button; these cases no longer count as "Cases needing work". Case page: the "Next step" box says the same. EN + ES.
- API: the overview rows and the case detail return `waiting_flags`, `waiting_rules`, `waiting_since`; overview rows also `supplier_name`.
- Tests: next-step order (unreviewed flags still first) and an end-to-end test on Case 2 (confirm fields, analyse, confirm matches, decide flags with one needs_info → waiting; accept it → ready). 514 backend tests pass (1 skipped), ruff; frontend lint, TypeScript, production build. Checked in the browser on the practice case, EN and ES.

## 2026-12-11 — Questions from "needs more information" flags in the supplier email (D-057)
- The chase email now asks each supplier the questions its open "needs more information" flags wait for: one line per flag from a fixed per-rule template (EN + ES), filled only with values the rule stored. Suppliers with only questions get their own entry, subject and intro.
- Checklist: each card lists the questions with the flag and case they come from. "Mark as asked" also records the ask on those flags (new columns `risk_flag.info_requested_at` / `_by`, migration `d4f1a7c3e826`, audit entry + case event).
- Today and the case page now say "asked on <date>" (the real ask) or "not asked yet" with a link to the supplier's email; the flag card says the same.
- Tests: templates for all eleven rules in both languages, fallback when a value is missing, questions-only email; end to end on Case 2 (question in the email, mark as asked, audited, a new needs-info decision resets it, accepting removes it) and archived cases ask nothing. 520 backend tests pass (1 skipped), ruff; frontend lint, TypeScript, production build. Checked in the browser on the practice case, EN and ES (without marking it as asked).

## 2026-12-12 — Labels for the values a rule used
- Flag card: "Values the rule used" (and "values then" on a reopened flag) now shows each input in words, in English and Spanish ("Manufacturing countries" / "Países de fabricación"), instead of the raw key. A key without a label still shows, spaced out.
- Test: `test_rule_input_labels.py` reads the rule code and `copy.ts` and fails if any input key a rule stores lacks an English or Spanish label. 522 backend tests pass (1 skipped), ruff; frontend lint, TypeScript, production build. Checked in the browser on the D-049 check case, EN and ES.

## 2026-12-12 — Home page: a real conflict from the demo case
- The welcome block shows one real disagreement instead of describing one: "Declared origin — Sources disagree: Certificate of origin VN = Declaration of origin VN ≠ Your records IE", and the flag it raised (R003, medium) with "Open this flag". The three points become one line ("Reads the documents → Finds conflicts → You decide"); the full points come back while the demo case has not been analysed. EN + ES; on phones the cards stay in one row.
- Backend: `GET /overview` returns `demo_snapshot` (`services/overview.py`, `demo_snapshot`): the first question in "Who says what" order where a statement has a "contradicts" link, its sources (documents by file name, your records last, at most 4) and the most serious open flag of a rule about that question (fixed map, e.g. declared origin → R002, R003, R010, R011, R008). Flag title in the requested language; Today reloads when the language changes. It never says which source is right.
- Case page: a `#flag-…` link from another page now opens and scrolls to that flag once the case has loaded (before, only links within the page did); flags leave room for the sticky menu.
- Tests: snapshot is empty before analysis, Case 2 gives the declared-origin conflict with R003 and a Spanish title, a case where sources agree gives none. 524 backend tests pass (1 skipped), ruff; frontend lint, TypeScript, production build. Checked in the browser: EN, ES, 375 px phone (no sideways scroll), and the link opens R003.

## 2026-12-12 — Home page: shorter intro
- The intro is one sentence that also says who OriginIQ is for (EN + ES), down from two longer ones. The "Made for… / not legal advice" line under the intro is removed: the footer already carries the legal note on every page. Text key `welcomeFor` deleted.
- Checks: frontend lint, TypeScript; checked in the browser in EN and ES (the footer note is still there). No backend change.

## 2026-12-12 — Home page polish 3–5: counters, one main button, test material hidden
- Today shows three counters instead of four, most serious first: "High flags open" (with the total of open flags), "Cases needing work", "Document fields to check". Each has a line saying why the number matters, or that all is clear (EN + ES). "Suppliers / products on file" is gone. On phones the three stack in one column.
- Work list: the first "To do" row (the list is already sorted most serious first) is marked "Start here" and has the only filled button; the other rows' buttons are outlined.
- Local database only (a deploy loads `load-demo` and never had these): the three "(Claude test)" check cases are archived (audited, reversible with "Show archived"); the practice case is renamed "Practice: hydraulic hose from Altamira" (audit entry `case.rename`). The practice guide and demo script are updated.
- Checks: frontend lint, TypeScript, production build. Browser: EN and ES, 1280 px and 375 px (no sideways scroll). No backend code change; no frontend unit-test runner exists yet (Playwright waits for owner approval).

## 2026-12-13 — Case report v2: an origin evidence review an analyst can file (D-058)
- New order, reader first: one-line disclaimer → **Snapshot** (status with its meaning, risk level = highest open flag severity naming the flag, 3–4 template lines that cite their sources) → **Actions** (gap · impact · action · who to ask · status; missing technical sheet / BOM = "recommended, depends on use") → **What the sources say (not a decision)** (matrix by question with agree / conflict / one source / no source) → analyst's conclusion → flags → **rules and their results** (not fired / open / resolved and why) → **technical appendix** (summary text and "written without AI", case facts, dashboard, statements in detail, sources with SHA-256, full audit trail). Full caveat once in the footer.
- R005 reads "No cross-reference document" with the part numbers **as printed** (e.g. `PX-HA12-800`, read back from the imported product row); the normalised form is a detail line. The unmatched part number is no longer repeated under "Other open points".
- Each open flag shows only its current decision; earlier ones fold into "N earlier decisions" (view only; the audit trail keeps every event).
- Wording (EN + ES): "Origin evidence review", "country of dispatch", "cross-reference (equivalence) table", "audit trail", "datos maestros", "registro de auditoría"; never "verified". Print: system fonts only, table headers repeat, no break inside a row, flag or the snapshot, appendix starts on a new page. On phones wide tables scroll inside the page.
- Tests: 11 new (`tests/test_report_v2.py`: order and appendix, snapshot conflict and agree, actions and who to ask, R005 as printed, needs-info "not asked yet", folded decisions with the audit trail intact, rule results, before analysis, sources matrix, Spanish); `test_report_api.py` updated for the new titles. 535 backend tests pass (1 skipped), ruff. Browser: the practice case report in EN and ES, 1280 px and 375 px (no sideways scroll). Not checked: an actual printed PDF.

## 2026-12-14 — Practice cases 2–4 (owner request)
- Three new practice cases, easy → hard, each a real situation an origin analyst handles: `02-valves` (yearly supplier declaration ended in December, shipments kept coming; a decided flag reopens when a new invoice arrives), `03-sensor` (production moved China → Viet Nam, ERP still CN, BOM mostly Chinese parts, manufacturing subsidiary, conclusion), `04-gearbox` (UK trader, Italian group, Romanian plant; IT vs RO documents, ERP copied from the trader, preferential EU claim kept apart, ambiguous date, unmatched company, part-number match confirmed only once proven).
- Generator `data/generators/make_practice_cases.py`: ERP exports with planted import problems not used in case 1 (unknown role "OEM", GTIN check digit, missing HQ country, missing supplier code, "England", "EU" as a country of origin), `documents/` for day one and `arrive-later/` for the supplier's answer.
- Spanish guides and answer keys in `docs/practice/` (`guia-0N-*.md`, `soluciones-0N-*.md`).
- Test `tests/test_practice_cases.py` (3 tests) walks each guide step by step: import counts, flags per step, reopen, chase-email lines, Today's next step, detach and resolved reason, re-import counts, conclusion.
- The Altamira practice case was archived (not deleted: it has review decisions, D-055); "Show archived" in Cases restores it. No code change for deleting cases: archive + limited delete already exist (D-055).

## 2026-12-24 — Sign-in rate limit on Render
- First deploy: 25 wrong codes in a row never got 429. Cause: Cloudflare sits in front of Render. New setting `CLIENT_IP_HEADER` (`CF-Connecting-IP` on Render) is what the limiter counts by; trusting all of Cloudflare's ranges was tried first and dropped (visitors leaving through Cloudflare could forge their address). 2 new tests.
