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

## Waiting for owner
- [ ] Review Stage 2, commit and push
- [ ] Decide D-006 (PDF library) before Stage 3 starts
- [ ] Approve moving to Stage 3

## Next — Stage 3 (documents)
- [ ] Synthetic PDF generator (reportlab, BSD) for the three golden cases
- [ ] PDF upload with type/size/hash checks; stored by hash
- [ ] Page-level text extraction (`document`, `document_page` tables)
- [ ] Deterministic field extraction with page, span and confidence
- [ ] Extraction review screen (confirm / correct one field)

## Backlog
See ROADMAP stages 3–9.
