# TASKS

## Done — Stage 1 (2026-12-05)
- [x] Git repo, README, MIT LICENSE, `.gitignore`, `.env.example`, CLAUDE.md
- [x] Backend skeleton (uv, FastAPI): `/api/v1/health` with DB check, standard error shape, tests, ruff
- [x] Frontend skeleton (Next.js + TypeScript): demo banner, disclaimer, live status card, `lib/copy.ts`, `lib/api.ts`
- [x] PostgreSQL 17 installed natively; `originiq` role + database; health shows DB OK
- [x] GitHub Actions CI workflow (backend tests with a Postgres service; frontend lint, types, build)

## Waiting for owner
- [x] GitHub repo created and pushed: https://github.com/alejandrotorred/originiq (CI green on first run)
- [ ] Approve moving to Stage 2

## Next — Stage 2 (data foundation)
- [ ] SQLAlchemy models + first Alembic migration (workspace, app_user, supplier tables, product tables, import_batch, source_record, case_event, audit_log)
- [ ] Synthetic supplier/product CSV + XLSX seed files with deliberate data-quality problems
- [ ] Import service: read file → detect columns → mapping → Pydantic row validation → preview → commit with provenance (sheet, row)
- [ ] Name/ID normalisation helpers with unit tests
- [ ] API: imports, suppliers, products (search/filter)
- [ ] Simple import screen in the frontend

## Backlog
See ROADMAP stages 3–9.
