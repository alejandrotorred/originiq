# TASKS

> **Next session: start with `docs/next-session-plan.md`** (2026-12-12): ordered to-do list, what waits for the owner, Criterio's view, GitHub repositories to choose from.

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

## Next — Stage 8.5: design and navigation (owner request 2026-12-09, before the deploy)
Goal: an elegant, modern interface that is easy to understand, with good transitions between sections. Today the screens work but look plain and unconnected.
- [x] 1. Review the current screens (2026-12-09): `docs/design/01-review.md`, 16 screenshots in `docs/design/review/`. Top problems: no home page for a newcomer, no visual hierarchy, case page 6–10 screens long, no design system, weak links between sections. Not covered: sign-in screen, report (own plan), contrast measurement (step 7). Ends with 5 questions for step 2
- [x] 2. Design direction (2026-12-09): `docs/design/02-direction.md` + mock-up canvas. Owner chose **A "Ledger"** (calm, top menu in three groups, Inter, blue accent) **with B's "Who says what" grid** (D-053)
- [x] 3. Design system (2026-12-10): tokens + shared parts in `frontend/app/globals.css`, React parts in `frontend/components/ui.tsx` (`Badge`, `Card`, `PageHeader`, `EmptyState`), Inter via `next/font`; every screen now uses the D-053 colours. Notes: `docs/design/03-system.md`. Not yet: layouts (steps 4–6), contrast measured (step 7)
- [x] 4. Home page (2026-12-10): welcome block above Today (what OriginIQ is, three points, who it is for, "Open the demo case" → Case 2, "How it works"), can be hidden and brought back ("What is OriginIQ?"), choice kept in the browser; EN + ES. The overview now returns `demo_case_id` (backend knows the demo titles). "Demo data" banner unchanged
- [x] 5. Navigation (2026-12-10): menu in three groups (Work · Data · Help) split by thin lines; below 900 px a "Menu" button opens the groups as a list (closes on Escape and on page change); breadcrumbs on case and document pages ("Cases / Case 2"); a document in a case links to it; browser tab names the case or file; EN + ES. Case → checklist link done in step 6
- [x] 6. Screen by screen redesign, folding in the practice-session fixes listed below (flag decision feedback, "Open report" placement, checklist "Add document" at the top, second upload stuck on "Uploading…")
  - [x] Case page (2026-12-10): header with Analyse again + report buttons, "Next step" box (backend `next_step`, same rule as Today), tabs (Flags · Who says what · Summary · Names and fields · Conclusion, address keeps the tab, arrow keys, "Go to flag" opens the Flags tab), side column (documents, "Case at a glance"), "Who says what" grid, flag decision feedback, report buttons also under the summary. Phone: 2,900 px instead of 8,200
  - [x] Modern finish of the design system (2026-12-10, owner asked "algo más moderno"): depth instead of borders (hairline ring + soft shadow), radius by level (12/8 px), Inter alternates (cv05, cv11, ss01), 36 px controls with a soft focus ring, brand mark (three sources → one origin), short fade on tab change / opened flag only, reduced motion respected
  - [x] Cases list (2026-12-10): "New case" in the header (form opens on demand), search by case/supplier/product, supplier + product under the title, flags as badges by severity, empty state
  - [x] Documents (2026-12-10): upload box at the top, badges for fields to check, "Upload another document" on the review page; second upload no longer stuck on "Uploading…"
  - [x] Checklist (2026-12-10): "Add a document you need" in the header, form opens at the top, message "Added: … Status now: Missing" + highlighted row, supplier filter on the table
  - [x] Today (2026-12-10): counters link to their screen (flag mix by severity), work list split into "To do" / "Ready for the file", each row says how much is left and its button opens the right case tab, documents to check grouped by case, compact "How the work flows" under the work list
  - [x] Document review (2026-12-10): breadcrumbs with the case, "Back to the case", progress bar + "Next field to check", fields open one at a time (buttons only on the open field), next unchecked field opens after a decision, confidence as a word; backend returns `case_title`
  - [x] Import data (2026-12-10): step bar (upload → match columns → check rows → save), dashed file box + kind choice with descriptions, mapping says if required fields are missing, preview folded, result counters, success card with "Go to Documents"
  - [x] How it works (2026-12-10): "In one picture" flow (lists + PDFs → OriginIQ compares → you decide), "On this page" links, each day step links to its screen, rule count fixed (eleven)
  - [x] Case → checklist link (2026-12-10): "Supplier paperwork" card on the case page; `/checklist?supplier=<id>` filters counters, drafts and table, with "Show all suppliers"; add form starts on that supplier
  - [x] Case period (2026-12-10, D-054): optional start + end dates, set on create or from the case header, suggested from the invoice dates (one click, never automatic); label "2026" / "Q1 2026" / "2 Jan 2026 – 15 Mar 2026"; Cases list: year filter, period under the title, search matches it; Today shows it next to the title
  - [x] Archive / delete (2026-12-10, D-055): Archive hides a case from Today and the Cases list ("Show archived", Restore); Delete only with no review decisions, typed title to confirm, documents detached and kept, audit entry keeps the case snapshot
- [x] 7. Check (2026-12-11): every colour pair measured (text 5.4–16.6 : 1, AA); an in-page audit on all 8 screens, EN + ES, 1024/1280 px and 375 px (contrast, sideways scroll, controls without a name); keyboard (skip link, menu, case tabs, focus ring); production build. Fixed: form field edges 1.5 → 3.3 : 1; Import data 24 px too wide on phones; tab titles stayed English; phone menu lost focus on Escape; "demo cases not loaded" flashed while loading; added "Skip to content". New screenshots 01–10 (report screenshot 05 kept: the report has its own plan), demo script updated. Not covered: a real screen reader (NVDA) and the printable report
- The printable case report keeps its own plan (Case report v2 below) but should use the same colours and type

## Home page polish (owner request 2026-12-12, from a Criterio review)
Criterio's 5 changes for the home page, in impact order; owner picks each one.
- [x] 1. Real conflict in the intro (2026-12-12): the overview returns `demo_snapshot` (first question where the demo case's sources disagree + the open flag that explains it; fixed rule-to-question map, no AI). Case 2 shows "Declared origin: Certificate VN = Declaration VN ≠ Your records IE" + R003 with "Open this flag". The three points shrink to one line; they come back while the demo case is not analysed. Case page now opens a `#flag-…` link coming from another page
- [x] 2. Shorter intro text (2026-12-12): one sentence that also says who it is for ("For trade-compliance analysts. OriginIQ puts your suppliers' documents next to your own records and shows what agrees, what conflicts and what is missing."), EN + ES; the "Made for…" line is gone (the footer keeps the legal note on every page)
- [x] 3. Three counters, each with its "so what" (2026-12-12): "High flags open" first (+ the total open), "Cases needing work", "Document fields to check"; each has a line saying why it matters, or that all is clear; "Suppliers / products on file" is gone. On phones the three stack
- [x] 4. One main button in the work list (2026-12-12): the first "To do" row (the list is sorted most serious first) has "Start here" and the only filled button; the others are outlined
- [x] 5. Test material hidden (2026-12-12, local database only; a deploy starts from `load-demo` and never had them): the three "(Claude test)" check cases are archived (audited; "Show archived" in Cases brings them back), the practice case is now "Practice: hydraulic hose from Altamira" (audited rename); the practice guide uses the English title
- [ ] Idea (optional): "Try it in 3 minutes" path for first-time visitors
- [ ] New screenshot `docs/screenshots/01-home.png` once the home page changes are done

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
- [x] Practice case prepared (2026-12-08): `data/practice/` (2 spreadsheets, 3 PDFs), guide `docs/practice/guia-practica.md`, answer key `docs/practice/soluciones.md`, test `tests/test_practice_case.py`
- [x] **Practice session 1: the owner played the analyst** (2026-12-09, in Spanish, all 10 steps). Log and format to repeat: `docs/practice/log-2026-12-09.md`; English interview answers: `docs/practice/interview-answers-en.md`. Demo data **not** reset on purpose: the practice case is the test case for the fixes below.
- [x] Next practice: done 2026-12-14 as three cases, easy → hard (owner chose 3 over 1 bigger case): `data/practice/02-valves`, `03-sensor`, `04-gearbox`; guides `docs/practice/guia-0N-*.md`, answer keys `soluciones-0N-*.md`, test `tests/test_practice_cases.py`. Altamira practice case archived (audited) before starting.
- [ ] **Practice sessions 2–4: the owner plays the analyst** (same format as the 2026-12-09 log). Case 2 is written for December 2026 (after 31 Dec its renewed declaration expires too).
- [ ] Owner will send external AI reviews of the platform; Claude evaluates each point (useful / with caveats / no) before anything is built.
- [x] Review 2026-12-09 (`docs/revision-2026-12-09.md`), proposal 1: rule R010, recorded origin not backed by any document (D-045)
- [x] Review proposal 1 follow-up: practice case 3 fires R010 (2026-12-14)
- [x] Review proposal 7: decision snapshot, reopen when values change, reason for "resolved" (D-046)
- [ ] Review proposal 7 follow-up: practice the reopen once in the UI. Prepared 2026-12-14: case 2 step 5 (new invoice reopens R006) and case 4 step 5 (confirmed part match reopens R005); done when the owner has practised it
- [x] Review proposal 8: analyst's conclusion (D-047)
- [ ] Review proposal 8 follow-up: record a conclusion in the next practice session (needs the owner's decision; never filled in by the system). Prepared 2026-12-14: case 3 step 7 and case 4 step 8
- [ ] Review 2026-12-09, next proposals in the owner's order: #3 preferential vs non-preferential, #2 manufacturing country vs declared origin
- [x] Review proposal 3: preferential vs non-preferential origin, a label only (D-048)
- [x] Review proposal 3 follow-up: practice case 4's invoice prints "Origin type: Preferential" / "Agreement:" (2026-12-14). Earlier note: A synthetic check case exists in the demo data: "D-048 check: preferential EU next to made-in DE (Claude test)"; "Reset demo data" removes it.
- [ ] Review proposal 3 follow-up (needs owner OK): import column for a recorded preferential origin + agreement in the product file (today product data has one origin, read as "kind not stated")
- [ ] Review 2026-12-09, next proposal in the owner's order: #2 manufacturing country vs declared origin
- [x] Review proposal 2: rule R011, made in one country, declared as another (D-049)
- [ ] Review proposal 2 follow-up: a demo or practice document where R011 fires (still open: in practice case 4 R002 takes over, by design). Synthetic check case in the demo data: "D-049 check: made in CN, declared DE (Claude test)"; "Reset demo data" removes it.
- [x] Review proposal 6: flags that rest on an unconfirmed low-confidence reading say so and link to it (D-050)
- [ ] Review proposal 6 follow-up (optional): say it in the case summary too (template + LLM checks), and on the Today list ("confirm 1 reading first")
- [x] Review proposal 5: R006 v2 checks the declarations' validity against the invoice dates; age limit per type, only without an end date (D-051)
- [ ] Review proposal 5 follow-up (optional): a reference date per case (customs entry date) instead of the invoice date; check the 24-month limit for long-term supplier's declarations (verify the legal reference first)
- [x] Small gap seen in the R011 browser check: "Values the rule used" shows raw input keys, also in Spanish. Done 2026-12-12: EN/ES labels for all 28 input keys (`ruleInputLabels` in `copy.ts`), also in "values then" of a reopened flag; test `test_rule_input_labels.py` fails if a rule adds a key without both labels. Not done: the values themselves (e.g. `preferential`, a match status) still show as stored
- [x] Review proposal 4: declarations that list several products; each origin belongs to the part number above it, other products' lines are set aside and listed (D-052). Demo Case 1's declaration now lists three products. Check case in the demo data: "D-052 check: declaration lists three products (Claude test)"; "Reset demo data" removes it (and only then does the demo Case 1 get the new three-product PDF).
- [ ] Review proposal 4 follow-up (optional): table layouts ("Part X | … | Origin Y" on one line) and documents that print all part numbers before all origins (D-052 limits)
- [ ] Review 2026-12-09: the rest of the table (#9 "Accept" wording, #10 printed names, #11 country names in other languages, #12 HS code from the invoice): owner to choose the order
- [ ] **After the practice (owner request 2026-12-09): suggested fixes in import notes.** Each import error/warning gets a "likely cause + suggestion" line, in the corrected file's cell notes, the "OriginIQ" sheet and the *Problems and warnings* table (EN + ES). Fixed rules, no LLM; never applied automatically, the person decides. First ideas from the practice file:
  - Duplicate code: compare cleaned names (no punctuation/case) + country + role; if they match, "probably the same supplier written twice; row N has more data; delete this row, or give it a new code if it is another company"
  - Unknown country: closest country name ("Portgal" → Portugal, PT), backed by other country columns in the row (Ships from)
  - Missing legal name: point to *Other names* if filled; otherwise check an invoice / company register or ask the supplier
  - DUNS too short: Excel may have dropped leading zeros (6345678 → 006345678?); confirm with the supplier
  - Unknown supplier code: look for a saved code with the same digits swapped or one digit off (`P-140` → `P-104`) and back it up with other clues in the row (part number prefix `VM-` = Vintermark; supplier makes that kind of product). Note: "Looks like a typo for P-104 (Vintermark Rubber): same digits swapped, part number starts with VM. Please confirm with whoever created the product."
  - Each suggestion also gives a ready-to-send question for the person who owns the data (owner request): what we have, what we think, "is it so? if not, which one is it?" (EN + ES, copy only, never sent)
  - Products (HS code, relationship) too; add any other notes the owner misses during steps 2 and 6
- [x] **After the practice (found 2026-12-09): flag decision gives no clear feedback.** Done 2026-12-10 (case page redesign): saved message, note cleared, current decision shown, same decision again needs a new note, a different one asks first. The owner clicked Accept / Needs info 7 times in 5 seconds on R005 (7 audit rows, last one "accept" by accident). `FlagCard` keeps the note in the box and shows no "saved" message. Fix: clear the note and show "Saved: Needs more information" after a decision; show the current decision next to the buttons; ask before replacing it with a different one.
- [x] **After the practice (owner request 2026-12-09): "Open report" is hard to find.** Done 2026-12-10: in the case header and under the summary. It sits at the top of the case page under "Analyse case"; the owner looked for it after the case summary. Add "Open report" / "Download report" below the summary too (`CaseView.tsx`).
- [x] **After the practice, own session (owner request 2026-12-09): Case report v2.** Done 2026-12-13 (D-058, `report-2`): "Do (first)", print styling and the report part of the terminology pass are built; 11 new tests in `tests/test_report_v2.py`. Not done: a printed-PDF check by eye (print CSS only reviewed in code), and the terminology pass outside the report (case screen, copy.ts). About 2 days; needs a DECISIONS entry and tests per section. Owner sent two drafts; reviewed together, agreed scope:
  - **Do (first):** executive snapshot at the top (case status with meaning, e.g. "Open — waiting for supplier clarification" when the latest decision on an open flag is needs_info; 3–4 line conclusion from a fixed template that cites evidence); action table (gap · impact · action · who to ask, from data: e.g. "Supplier: Altamira" · status); matrix by attribute (declared origin, manufacturing site, manufacturer, ship-from, HQ) with sources and "agree / conflict"; R005 explained as "no cross-reference document", part numbers as printed (`PX-HA12-800`), normalised form only as detail; rule catalogue with each rule's result (not fired / resolved / open); resolved flags with the real reason; "written without AI" moved to the technical appendix.
  - **Then:** sober print-friendly styling (system-ui, no external fonts: CSP), `@media print` (no breaks inside cards/rows, repeating table headers); EN/ES terminology pass (Country of Dispatch, Cross-Reference / Equivalence table, Master Data, Audit Trail).
  - **With care:** dedupe only in the view, never in data: show the current decision, fold earlier ones ("8 earlier decisions"), keep the full audit trail in the appendix (grouping allowed, no rows dropped). Keep a one-line disclaimer at the top plus the full text in the footer. No "Verified value" / "Verification report" wording (implies the system decides): use "Stated value", "Origin evidence review". Missing tech sheet / BOM = "recommended, depends on use" (BOM matters for preferential origin), not a blocker. Risk level only if derived from a fixed rule (highest open flag severity). "Owner" = who to ask, from the data.
  - **Do not copy from the drafts:** "R003 dismissed after confirming the Gebze plant" (wrong: resolved because the reviewer corrected the ERP to TR; resolved ≠ dismissed); "R009 validated by normalising" (wrong: a reviewer corrected the field); Inter web font; designing for the portfolio instead of for the analyst.
  - Supersedes the next item where they overlap.
- [x] **After the practice (owner request 2026-12-09): make clear in the report that "declared origin" is what a source says.** Done 2026-12-13 with report v2 (D-058): lines lead with the source ("TR according to practice_invoice.pdf"), section "What the sources say (not a decision)", latest decision with an "N earlier decisions" fold, "datos maestros" in ES. The owner read lines like "Altamira … indicates the declared origin is TR" as "the origin is Turkey". Ideas: lead with the source ("According to Altamira's invoice: declared origin TR"), a heading such as "What the sources say (not a decision)"; also show only the latest flag decision with an "earlier decisions (N)" fold, and translate "Product master data" in ES.
- [x] **After the practice (owner request 2026-12-09): open "needs more information" flags go into the supplier email.** Done 2026-12-11 (D-057): one line per flag from fixed per-rule templates, shown with its flag on the Checklist, "mark as asked" recorded on the flag; Today says "asked on" / "not asked yet". Today the chase draft only lists checklist documents; in the practice it missed the cross-reference table the reviewer asked for on R005. When a flag's latest decision is needs_info and the case supplier is the one to ask, add a line per flag from a fixed per-rule template (EN + ES), e.g. R005: "Please send a cross-reference table confirming that our PX-HA12-800 corresponds to Korsvik's KH-2SN-08-0800." Show which flag each line comes from; still copy only, never sent; "mark as asked" also records it on the flag (audited). Needs a DECISIONS entry.
- [x] **After the practice (found 2026-12-09): Today says "Ready — export the report" while a flag waits for the supplier.** Done 2026-12-11 (D-056): new step `waiting_for_info`, Today group "Waiting for an answer", same line on the case page. "Asked on" is the needs-info decision time until the flag chase email exists. `overview.py` picks `report` once every flag has a decision, so a needs_info flag counts as done. Add a step between review_flags and report, e.g. `waiting_for_info` ("Waiting for Altamira: cross-reference for R005 — asked on …"); keep "export for the file" available. Same status as the report v2 banner.
- [x] **After the practice (owner 2026-12-09): the checklist screen is confusing.** Done 2026-12-10: add button at the top, message with the new status, highlighted row, supplier filter. The "Add a document you need" form is at the very bottom, after the chase list and the long table; the owner could not find it, then was unsure whether the items were added (added one extra P-101 declaration with no product by mistake). Ideas: "Add document" button at the top that opens the form; after adding, show "Added: … — status Missing / Expires soon (51 days)" and highlight the new row; filter the table by supplier.
- [x] **After the practice (bug found by the owner 2026-12-09): second PDF upload needs a page refresh.** Fixed 2026-12-10: the form resets before going to the review page; "Upload another document" button added. `DocumentsPanel` sets `busy` and goes to `/documents/{id}`, but never resets `busy`/`file`; on Back, Next keeps the old component state, so the button stays on "Uploading…". Fix: reset the form before navigating (and clear the file input). Owner's idea: an "Upload another document" button on the document review page that goes back to `/documents`.
- [x] **Owner idea (2026-12-10): organise cases by period.** Done 2026-12-10 (D-054). Some cases cover different periods (for example a yearly supplier declaration review, or Q1 vs Q2 shipments). Ideas: an optional period on the case (year, quarter or a date range; could be suggested from the invoice dates in the case), shown in the case header; group or filter the Cases list and Today by period, plus search by supplier/product. Needs a migration + EN/ES text; fits with the Cases screen in Stage 8.5 step 6 or right after it. Decide first: free text label vs real dates (dates allow sorting and "cases for 2026").
- [x] **Owner idea (2026-12-10): delete a case.** Done 2026-12-10 as archive + limited delete (D-055). Push-back: the audit log is the point of the product, so a decided case should not vanish. Proposal: **Archive** (hidden from Today and the Cases list, "Show archived" to see and restore it, audit log entry) for any case; real **Delete** only for a case with no flag decisions yet (made by mistake, a test), with a confirm step and an audit entry that records title and who deleted it. Needs a DECISIONS entry before building.
- [x] The two security-fix commits (`4f2d919`, `a84ffd5`) are on GitHub (checked 2026-12-09)
- [ ] Decide large workbooks for the corrected copy (today: refused over 250,000 cells across all sheets; importing large files already works):
  - Option 1 (recommended, a few hours): a light copy with only the imported sheet, built from the rows already read, with the same colours, notes and "OriginIQ" sheet
  - Option 2 (2–3 days): rewrite only the imported sheet inside the original file and copy every other part untouched; also keeps charts and images

## Found while preparing practice cases 2–4 (2026-12-14), for the owner to decide
- [ ] Idea: a faster way to confirm fields. Today every field of every PDF is confirmed one by one, and Today says "check fields" until all are (about 25 clicks for case 4). Push-back: a "confirm all" button would let people confirm what they never read, which breaks "nothing unchecked is treated as fact". A safer middle: "Confirm the high-confidence fields on this page" after the page has been shown, keeping low-confidence ones for one-by-one review. Needs a DECISIONS entry.
- [ ] Question: R006 marks an old declaration "expired" on the check date even when it still covers past invoices in the case (practice case 2 step 6: the analyst accepts it with a note). Option: say "expired, but covers the invoices of …" in the text, so the reason to keep it is visible. Rule change → new rule version.

## Proposed — Stage 9 (rest, waiting for owner approval to continue)
Plan and reasons: `docs/07-daily-use-and-small-teams.md` (D-042)
- [ ] 9.3 Batch check: many PDFs at once, suggested supplier/part, grouped into cases after the person confirms
- [ ] 9.5 Easy start: empty workspace, template spreadsheet, plain-word help
- [ ] Try it with 2–3 people in purchasing or inventory jobs (synthetic data only)

## Backlog
- [ ] Ideas for small teams, not approved yet (calendar reminders, "answer the customer" pack, product view, supplier upload link, live Excel connection): `docs/07-daily-use-and-small-teams.md` → "Ideas for later"
- [ ] Spanish for spreadsheet parse errors ("The file is empty." etc.; import issues are done, D-044)
See ROADMAP stages 3–9.
