# TASKS

## Done — Stage 1 (2026-12-05)
- [x] Git repo, README, MIT LICENSE, `.gitignore`, `.env.example`, CLAUDE.md
- [x] Backend skeleton (uv, FastAPI): `/api/v1/health` with DB check, standard error shape, tests, ruff
- [x] Frontend skeleton (Next.js + TypeScript): demo banner, disclaimer, live status card, `lib/copy.ts`, `lib/api.ts`
- [x] PostgreSQL 17 installed natively; `originiq` role + database; health shows DB OK
- [x] GitHub Actions CI workflow (backend tests with a Postgres service; frontend lint, types, build)

- [x] GitHub repo created and pushed: https://github.com/alejandrotorred/originiq (CI green on first run)

## Done — Stage 2 (2026-12-05)
- [x] SQLAlchemy models + first Alembic migration (workspace, app_user, supplier + alias/identifier/address, product + identifier, supplier_product_relationship, import_batch, source_record, investigation_case, case_event, audit_log)
- [x] Synthetic `data/demo/suppliers.csv` + `products.xlsx` with planted data-quality problems (listed in `data/demo/README.md`), built by `data/generators/make_seed_files.py`
- [x] Import service: read file → detect columns → suggested mapping → row validation → preview → commit with provenance (file, sheet, row) + audit log entry
- [x] Name / ID / country / HS code / GTIN normalisation helpers with unit tests
- [x] API: workspaces, imports (upload, mapping, commit), suppliers and products (search, filter, detail)
- [x] Import screen in the frontend (`/imports`)
- [x] `uv run python -m app.cli init-demo` creates the demo workspace

- [x] Owner approved D-006 (pdfplumber + reportlab) and Stage 3

## Done — Stage 3 (2026-12-05)
- [x] Synthetic PDF generator (reportlab, dev-only): 8 PDFs for the three golden cases in `data/demo/documents/`, byte-identical on every run, plus hand-checked `expected_fields.json`
- [x] PDF upload with signature/size/page/text/encryption checks; stored by SHA-256; duplicate upload returns the existing document
- [x] Page-level text (`document`, `document_page` tables, migration 72d6b40824e8)
- [x] Deterministic field extraction with page, character span, normalised value and explained confidence (`document_extraction`)
- [x] Review API (confirm / correct / reject, audited) and screens: `/documents` (upload + list) and `/documents/[id]` (fields + highlighted page text)

- [x] Stage 3 committed; owner approved Stage 4

## Done — Stage 4 (2026-12-05)
- [x] Cases API (list, create, detail, attach/detach documents, analyse) and `load-demo` command: the three golden cases with their PDFs
- [x] Match document mentions (supplier / manufacturer names, part numbers) to suppliers/products: candidates with method, score and difference; only exact identifiers auto-confirmed; confirm / reject audited (`entity_match_candidate`)
- [x] Build `origin_claim` + `evidence_item` rows from master data and reviewed document fields, each with its source; supports / contradicts links between claims
- [x] New extracted field `manufacturing_country` ("Manufacturing site" line), extractor `doc-rules-2`
- [x] Screens: `/cases` (list + create) and `/cases/[id]` (origin picture side by side, matches with Confirm / Reject, fields to review, documents)
- [x] Case 2 shows HQ / ship-from / manufacturing / declared values side by side with sources (test + browser check)

- [x] Stage 4 pushed; owner approved Stage 5

## Done — Stage 5 (2026-12-06)
- [x] Rules R001–R009 as versioned pure functions (`app/rules`), with unit tests; thresholds in the `rule_definition` table
- [x] Flags store rule id, rule version, inputs and evidence (document, page, span, excerpt); kept across re-analysis by fingerprint; resolved when the rule stops firing
- [x] Golden test: Case 1 → none; Case 2 → R003, R004, R006, R008, R009; Case 3 (after the scripted "China" correction) → R002, R005, R007
- [x] Every flag traces to its sources (AC6 test); evidence links open the document with the field highlighted
- [x] Review decisions on flags (accept / dismiss with note / needs info), append-only `review_decision` + audit log
- [x] Case dashboard: five dimensions, each with its inputs and limits; open-flag counts on the case list
- [x] Product "Country of origin (as recorded)" import field; seed PRD-2002 = IE (planted for R003)

- [x] Stage 5 pushed; owner approved Stage 6

## Done — Stage 6 (2026-12-06)
- [x] `app/llm`: `LLMClient` interface, `NoLLM` default, Ollama adapter (standard library only), validate → retry once → give up loop
- [x] Evidence pack (EV / FL / RS ids) and deterministic template narrative; both paths pass the same checks (D-028)
- [x] Checks: schema, unknown citation ids, countries / rule ids not in cited evidence, "origin established" wording, required caveat
- [x] `narrative` table (migration 16d24d3a673c) with provider, model, prompt version + hash, attempts, tokens, cost, pack snapshot; audited + case timeline
- [x] API `GET/POST /workspaces/{ws}/cases/{case}/narrative`; "Case summary" panel on the case page with citation links
- [x] AC7 tests with the LLM off (all three golden cases) and on (scripted fake LLM), plus hallucination tests (invented id, unsupported country, deciding origin, not JSON, provider down)
- [x] Fixed a flaky Stage 5 test: flag decisions now get their timestamp in Python, so history order is stable

## Done — Stage 7 (2026-12-06)
- [x] Case report: `GET /workspaces/{ws}/cases/{case}/report` (HTML, `?download=true`), escaped + no-script CSP; "Open report" / "Download report" on the case page (D-029)
- [x] Demo reset: `POST /workspaces/{ws}/demo/reset`, `cli reset-demo`, "Reset demo data" on the home page; demo workspaces only; audit log kept (D-030)
- [x] Benchmark: `cli benchmark` → `docs/benchmark/results.{md,json}`; method + manual protocol in `docs/benchmark/README.md` (D-031)
- [x] Five-minute demo script (`docs/demo-script.md`), screenshots (`docs/screenshots/`), AC1–AC9 evidence (`docs/acceptance.md`)
- [x] Case event timestamps set in Python (stale-summary check right inside one transaction)

## Done — Stage 8 part 1: hardening, no accounts needed (2026-12-06)
- [x] Sign-in with shared access code + signed session tokens; frontend sign-in form; files fetched with the token (D-032)
- [x] Production settings guard (fail closed); API docs off outside development
- [x] Rate limits per client and bucket, 429 with `Retry-After` (D-033)
- [x] JSON request logs, request ids, safe 500s, security headers (D-034)
- [x] PDF parsing in a child process with timeout, memory cap (Linux), max 2 parallel (D-035)
- [x] Browser check with sign-in on: wrong code refused, right code works, report 401 without token / 200 with, PDF upload through the child process

- [x] Stage 8 part 1 pushed; security review follow-ups pushed; CI actions on Node 24 (frontend job on Node 24), CI green

## Done — Stage 8 part 2 prep, no accounts needed (2026-12-06)
- [x] `cli prestart` (settings check → `alembic upgrade head` → load demo) + `backend/scripts/start.sh` (uvicorn with proxy headers, no access log), tests (D-036)
- [x] Free-tier limits re-checked; proposal Render + Neon + Vercel (D-037); `docs/deploy.md` with env vars, checks, backups, uptime

## Done — Stage 8 part 2: Render config (2026-12-07)
- [x] Owner accepted D-037 (Render + Neon + Vercel)
- [x] `render.yaml` Blueprint (free plan, uv build, start script, health check, secrets asked in the dashboard) + test (D-038)
- [x] `docs/deploy.md` §0: step-by-step for Neon → Render → Vercel → CORS
- [x] Successful health checks no longer logged

## Done — Spanish screens (2026-12-07, owner request)
- [x] `en` + `es` copy with the same keys (type-checked); `useT()` hook; `EN | ES` switch top-right, remembered in the browser (D-039)
- [x] Browser check: home, case and document screens in both languages; reload keeps the choice; phone width

## Done — Simpler navigation (2026-12-07, owner request)
- [x] Menu bar on every page; "Today" work list from `GET /overview` with one next step per case (D-040)
- [x] "How it works" guide page (who, where the data comes from, a normal day, glossary) in EN and ES
- [x] Tests: overview service + API (3); lint, types, production build; browser check desktop + phone, EN + ES

## Done — Spanish backend text, part 1: flags (2026-12-07, owner request)
- [x] Rules return messages (key + values); flags store them next to the English text; the API answers in the `Accept-Language` language (D-041)
- [x] Rule names, descriptions and suggested actions in Spanish; the frontend sends the EN | ES choice and reloads the case when it changes
- [x] Tests: catalog parity, rendering, language choice, Spanish flags API, old rows stay English (18 new); lint, types, build; browser check of case 3 in ES

## Done — Spanish backend text, part 2 (2026-12-07, owner request)
- [x] Extraction notes, template case summary, printable report, place labels ("· página 1") and API error messages in Spanish (D-041)
- [x] Document and summary screens reload when the language changes; the report and errors follow the same switch
- [x] Tests: 9 new (error table in sync with the code, labels, notes, summary, report, documents API, LLM summary stays as written); 392 backend tests pass; lint, types, build; browser check of case 3 summary and report in ES

## Waiting for owner
- [ ] Create the Neon, Render and Vercel accounts and follow `docs/deploy.md` §0 (no card); then share the two addresses
- [ ] Manual baseline: time the 3 cases by hand with the protocol in `docs/benchmark/README.md` (needs a person; ideally someone who has not seen the answer keys)
- [ ] Hosted LLM adapter: pick a provider (or none) — needs an account/API key and may cost money (D-008)
- [ ] Playwright for AC1/AC3 browser tests? (new tool; optional)

## Next — Stage 8 part 2 (deploy)
- [ ] First deploy + the checks in `docs/deploy.md` §3; set `FORWARDED_ALLOW_IPS` from the host's docs
- [ ] Public link with "Demo data" label; add it to README

## Done — Stage 9.1–9.2: checklist and chase list (2026-12-07, owner approved D-042)
- [x] 9.1 `document_requirement` table (migration 3e9a7c1b5d42); checklist service with five states (expired, missing, due soon ≤ 60 days, no end date, OK); "valid until" from the PDF or the reviewer's correction; counts on Today (D-043)
- [x] 9.2 Chase list per supplier with EN/ES email drafts from fixed templates (copy only, never sent); "I sent it: mark as asked" stores the date, audited
- [x] `/checklist` screen (menu: Checklist / Control de documentos): status boxes, drafts with Copy, full list, add/remove form; "How it works" has a new step
- [x] Demo loads 7 checklist items; `cli load-demo` reports them
- [x] Tests: 12 new (states and edges, best document, drafts in EN and ES, demo statuses, day changes, correction and rejection, add/remove with audit, duplicate refused in ES, database duplicate guard, chase grouping, mark as asked); 404 backend tests pass; lint, types, build; browser check desktop + phone, EN + ES
- [x] Fixed: on phones, pages with a wide table were wider than the screen (`.stack` column now never grows past the screen)

## Done — Stage 9.4: Excel round trip (2026-12-08, owner approved D-044)
- [x] Re-import the same file: each row new / changed (field by field, before → after) / unchanged; codes missing from the file are listed, never deleted; an empty cell never erases
- [x] Commit updates only the changed fields, moves provenance to the newest row, one audit entry per changed record (before / after)
- [x] Uploaded file stored on the import (migration a7d3e5f20b18); "Download corrected file": country codes and codes in capitals written back (yellow), errors red, warnings orange, a note on each cell, an "OriginIQ" sheet; formulas never overwritten; values written as text; CSV comes back as .xlsx
- [x] Import issues as messages, so the screen and the file notes follow EN | ES (clears the backlog item)
- [x] Screen: new / changed / unchanged counts, "What changes" table, "not in this file" note, download card; field labels in Spanish
- [x] Tests: 11 new; 415 backend tests pass; lint, types, build; browser check (ES, desktop + phone) with validation and download only, so the shared demo data was not changed
- [ ] Next part (needs owner OK): accept a change found in documents (for example the recorded origin vs the certificate) inside OriginIQ, so it also goes into the corrected file

## Next session (planned 2026-12-08 with the owner)
- [ ] **Practice session: the owner plays the analyst.** Prepare a new realistic but fully fictional practice case (supplier + product spreadsheets with planted problems, 2–3 supplier PDFs), and a step-by-step guide in Spanish: what each file is, what to look at on each screen, what to decide. The owner does each step in the app; Claude checks the result in the database / screens, corrects, and explains why. Goal: the owner understands the whole flow (import → fix in Excel → re-import → documents → case → flags → report → checklist and chase list) and can defend it in an interview. Synthetic data only, labelled "Demo data".
- [ ] Push the two security-fix commits (`4f2d919`, `a84ffd5`): waiting for the owner's OK
- [ ] Decide large workbooks for the corrected copy (today: refused over 250,000 cells across all sheets; importing large files already works):
  - Option 1 (recommended, a few hours): a light copy with only the imported sheet, built from the rows already read, with the same colours, notes and "OriginIQ" sheet
  - Option 2 (2–3 days): rewrite only the imported sheet inside the original file and copy every other part untouched; also keeps charts and images

## Proposed — Stage 9 (rest, waiting for owner approval to continue)
Plan and reasons: `docs/07-daily-use-and-small-teams.md` (D-042)
- [ ] 9.3 Batch check: many PDFs at once, suggested supplier/part, grouped into cases after the person confirms
- [ ] 9.5 Easy start: empty workspace, template spreadsheet, plain-word help
- [ ] Try it with 2–3 people in purchasing or inventory jobs (synthetic data only)

## Backlog
- [ ] Ideas for small teams, not approved yet (calendar reminders, "answer the customer" pack, product view, supplier upload link, live Excel connection): `docs/07-daily-use-and-small-teams.md` → "Ideas for later"
- [ ] Spanish for spreadsheet parse errors ("The file is empty." etc.; import issues are done, D-044)
See ROADMAP stages 3–9.
