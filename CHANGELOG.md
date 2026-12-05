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
