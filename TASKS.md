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

## Waiting for owner
- [ ] Review Stage 4 and push
- [ ] Approve moving to Stage 5

## Next — Stage 5 (rules & dashboard)
- [ ] Rules R001–R009 with unit tests, each flag storing rule id, version and evidence
- [ ] Golden test: each demo case yields exactly its expected flags
- [ ] Flag detail with evidence trace; review decisions; case dashboard

## Backlog
See ROADMAP stages 3–9.
