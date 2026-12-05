# OriginIQ

> **Demo data only.** All companies, products and documents in this project are fictional.
> OriginIQ supports human review. It does **not** make legal country-of-origin determinations, classify goods or give legal advice.

An evidence-first copilot that helps trade and supply-chain analysts investigate supplier and product origin, reconcile documents, surface compliance risks, and produce auditable case reports.

**Status:** Stage 1 (project foundation). Only a health page and API exist so far. See [ROADMAP.md](ROADMAP.md).

## Planning documents

Start with [docs/00-stage0-summary.md](docs/00-stage0-summary.md). Decisions are in [DECISIONS.md](DECISIONS.md). The original brief is in [docs/MASTER_BRIEF.md](docs/MASTER_BRIEF.md).

## Stack

| Part | Tech |
|---|---|
| Backend | Python 3.13, FastAPI, SQLAlchemy, Alembic, Pydantic, managed with [uv](https://docs.astral.sh/uv/) |
| Database | PostgreSQL 17 (installed natively, no Docker) |
| Frontend | Next.js + TypeScript |
| Tests / lint | Pytest, Ruff, ESLint, TypeScript compiler; GitHub Actions CI |

## Local setup (Windows)

Requirements: Python 3.13, uv, Node.js 22+, PostgreSQL 17.

1. **Environment file.** Copy `.env.example` to `.env` and set real passwords. `.env` is git-ignored.
2. **Database.** Create the app user and database (replace the password with the one in your `.env`):
   ```powershell
   & "C:\Program Files\PostgreSQL\17\bin\psql.exe" -h 127.0.0.1 -U postgres -c "CREATE ROLE originiq LOGIN PASSWORD 'your-password'" -c "CREATE DATABASE originiq OWNER originiq"
   ```
3. **Backend.**
   ```powershell
   cd backend
   uv sync
   uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
   ```
   Health check: <http://127.0.0.1:8000/api/v1/health> · API docs: <http://127.0.0.1:8000/docs>
4. **Frontend** (second terminal).
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
   Open <http://localhost:3000>. The status card shows whether the backend and database are reachable.

## Tests and checks

```powershell
cd backend; uv run pytest; uv run ruff check .; uv run ruff format --check .
```
```powershell
cd frontend; npm run lint; npx tsc --noEmit
```

The database integration test is skipped automatically when PostgreSQL is not reachable.

## Project layout

```
backend/   FastAPI app (app/api = thin routes, app/services = logic, app/rules, app/llm)
frontend/  Next.js app (lib/copy.ts holds all UI text; lib/api.ts is the API client)
docs/      Stage 0 research and planning
data/      synthetic demo data (from Stage 2)
```

## Licence

[MIT](LICENSE)
