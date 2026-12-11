# OriginIQ

> **Demo data only.** All companies, products and documents in this project are fictional.
> OriginIQ supports human review. It does **not** make legal country-of-origin determinations, classify goods or give legal advice.

An evidence-first copilot that helps trade and supply-chain analysts investigate supplier and product origin, reconcile documents, surface compliance risks, and produce auditable case reports.

**Status:** Stage 7 (report and demo). You can import supplier and product spreadsheets, upload supplier PDFs and review the fields read from them, and group documents in a case. Analysing a case matches names and part numbers to your records, shows every statement about origin with its source, and runs nine rules whose flags each trace back to the exact document text. A short case summary cites the evidence behind every sentence; it is written by a fixed template, or by a local AI model (Ollama) if you turn one on, and an AI answer is only shown if every citation and country checks out. Each case can be exported as a printable report, and one click resets the demo. See [ROADMAP.md](ROADMAP.md) and the [five-minute demo script](docs/demo-script.md).

![Case 2: flags, next step and case at a glance](docs/screenshots/03-case2-flags.png)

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
   uv run alembic upgrade head           # create / update the database tables
   uv run python -m app.cli init-demo    # create the demo workspace (safe to re-run)
   uv run python -m app.cli load-demo    # optional: demo spreadsheets, PDFs and the 3 golden cases
   uv run python -m app.cli reset-demo   # optional: wipe the demo workspace, reload it and analyse the cases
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
5. **Try an import.** Open <http://localhost:3000/imports>, upload `data/demo/suppliers.csv` (kind: Suppliers), check the mapping, validate, save. Then do the same with `data/demo/products.xlsx` (kind: Products). The planted problems are listed in [data/demo/README.md](data/demo/README.md).
6. **Try a document.** Open <http://localhost:3000/documents> and upload a PDF from `data/demo/documents/` (for example `case3_declaration.pdf`). On the review screen, click a field to see where it was found, and correct the one marked "needs attention" (type `China`). Uploaded files are saved in `data/uploads/` (git-ignored).
7. **Try a case.** Run `load-demo` (step 3), open <http://localhost:3000/cases>, open Case 2 and click **Analyse case**. The origin picture shows head office (IE), ship-from (NL), manufacturing site (no statement) and declared origin (VN) separately, each with its source, and marks the two different manufacturer names as a conflict. In Case 3, confirm or reject the near part number `TV-PS4810-B`.
8. **Read the flags.** After analysing, the case page shows the dashboard and the flags (Case 2: five rules). Open a flag to see the rule and its version, why it fired, the values it used and the evidence; click **open** on an evidence line to jump to the highlighted text in the document. Record a decision (a dismissal needs a note). In Case 3, correct "P.R. China" to China on the declaration and analyse again: the conflict flag R002 appears and two flags are resolved.
9. **Export the report.** On a case page click **Open report**: one printable page with the summary, case facts, dashboard, flags with their evidence, every statement, gaps, sources, the rules that ran and the case history, with the reviewer caveat. Use the browser's Print → Save as PDF for a PDF, or **Download report (HTML)**.
10. **Start over.** On the home page, **Reset demo data** reloads the three cases with their known flags (demo workspaces only; the audit log is kept).

## Benchmark (synthetic data)

Method and limits: [docs/benchmark/README.md](docs/benchmark/README.md). Latest numbers: [docs/benchmark/results.md](docs/benchmark/results.md). Run it with `cd backend; uv run python -m app.cli benchmark` (it leaves no data behind).

On the three synthetic golden cases (measured 2026-12-06, Windows 10 laptop, LLM off):

| Measure | Assisted (machine) | Manual baseline |
|---|---|---|
| Expected rule hits found | 8 of 8 (precision 1.00, recall 1.00) | not measured yet |
| Answer-key fields read exactly | 58 of 58; 4 low-confidence fields sent to a person | not measured yet |
| Unsupported statements in case summaries | 0 of 25 (template; 0 by design) | not measured yet |
| Human corrections needed by the scripted demo | 1 ("P.R. China" → China) | — |
| Machine time per case (analysis + summary) | 0.11–0.17 s | not measured yet |

**What this does and does not show:** the extractor and rules were written for these synthetic layouts, so these numbers show the pipeline does what it was built to do. They are not accuracy on real documents, and there is no time-saving claim until a person times the manual baseline (protocol in the benchmark README).

## Tests and checks

```powershell
cd backend; uv run pytest; uv run ruff check .; uv run ruff format --check .
```
```powershell
cd frontend; npm run lint; npx tsc --noEmit
```

Database tests are skipped automatically when PostgreSQL is not reachable. When it is, they run the migrations and wrap each test in a transaction that is rolled back, so your data is not changed.

## Project layout

```
backend/   FastAPI app (app/api = thin routes, app/services = logic, app/rules, app/llm)
frontend/  Next.js app (lib/copy.ts holds all UI text; lib/api.ts is the API client)
docs/      planning, demo script, acceptance evidence, benchmark, screenshots
data/      synthetic demo spreadsheets and PDFs (data/demo) and the scripts that build them (data/generators)
```

## Licence

[MIT](LICENSE)
