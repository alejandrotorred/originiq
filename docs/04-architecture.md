# 04 — Technical architecture

**Status:** Stage 0 proposal · **Date:** 2026-12-05

## 1. Big picture (plain English)

Three parts on one laptop:

1. **Frontend** (Next.js + TypeScript) — the screens the analyst clicks. It holds no business logic; it only calls the API.
2. **Backend** (Python + FastAPI) — receives files, extracts data, runs rules, writes reports. All logic lives in plain Python "service" modules so it can be tested without a browser.
3. **Database** (PostgreSQL) — the single source of truth. Files are stored on local disk; the database stores their path, hash and metadata.

The LLM is an optional plug-in behind one interface. With no LLM configured, everything still works.

```mermaid
flowchart LR
  subgraph Browser
    UI[Next.js UI]
  end
  subgraph Backend[FastAPI backend]
    API[API routes - thin]
    ING[ingest service<br/>CSV/XLSX]
    DOC[document service<br/>PDF text + fields]
    MATCH[matching service<br/>entity resolution]
    CLAIM[claims service<br/>claims + evidence]
    RULES[rules engine<br/>R001..R010]
    SCORE[dimensions service]
    NARR[narrative service]
    REP[report service]
    AUD[audit service]
    LLM[llm_client interface]
  end
  DB[(PostgreSQL)]
  FS[(Local file storage<br/>data/uploads)]
  OLL[Ollama - optional]
  EXT[Hosted LLM API - optional, opt-in]

  UI -->|JSON over HTTP| API
  API --> ING & DOC & MATCH & CLAIM & RULES & NARR & REP
  ING --> DB
  DOC --> FS
  DOC --> DB
  MATCH --> DB
  CLAIM --> DB
  RULES --> DB
  SCORE --> DB
  NARR --> LLM
  LLM -.-> OLL
  LLM -.-> EXT
  NARR --> DB
  REP --> DB
  API --> AUD --> DB
```

## 2. Data flow for one case

1. **Ingest** CSV/XLSX → Pandas reads → column mapping → Pydantic validates each row → rows stored with `source_record` (file, sheet, row number).
2. **Upload** PDF → check type/size/hash → save to `data/uploads/<workspace>/<case>/<sha256>.pdf` → extract text **per page** → store `document_page` rows.
3. **Extract fields** → deterministic extractors (regex/label patterns for the known synthetic layouts) produce candidate fields with page number, character span and confidence. Optional LLM extractor adds candidates, also validated by schema; LLM candidates are marked `method=llm` and always need review.
4. **Match** → normalise names (lowercase, strip legal suffixes like "Ltd", "GmbH", punctuation), IDs and addresses → exact ID match, then normalised-name match, then similarity score → anything not certain becomes an `entity_match_candidate` for the analyst to confirm.
5. **Claims** → every extracted country/manufacturer/identifier becomes an `origin_claim` (or field claim) with *who* asserted it, *where*, *when*. Links to its source are `evidence_item`s.
6. **Rules** → engine loads enabled `rule_definition`s, runs each pure function over the case data, writes `risk_flag`s with rule id + version + evidence refs.
7. **Review** → analyst decisions go to `review_decision` (never overwrite machine output).
8. **Narrative** → structured findings + evidence ids → LLM (if on) → JSON validated against schema → every cited id checked → otherwise fallback template.
9. **Report** → Jinja2 HTML template → download; PDF through browser "Print to PDF" in MVP (no extra dependency).

## 3. Proposed folder structure

```
OriginIQ/
├── README.md               # what it is, how to run, demo-data notice, disclaimer
├── DECISIONS.md  ROADMAP.md  TASKS.md  CHANGELOG.md
├── LICENSE                 # decision pending (D-006)
├── .env.example  .gitignore
├── docs/                   # Stage 0 pack, interview-prep.md, data dictionary
├── backend/
│   ├── pyproject.toml      # managed with uv
│   ├── alembic/            # database migrations
│   ├── app/
│   │   ├── main.py         # FastAPI app factory
│   │   ├── config.py       # settings from env; display name lives here
│   │   ├── db/             # SQLAlchemy models + session
│   │   ├── schemas/        # Pydantic request/response + LLM output schemas
│   │   ├── api/            # route handlers (thin: validate → call service → return)
│   │   ├── services/       # ingest, documents, matching, claims, scoring, narrative, report, audit
│   │   ├── rules/          # one file per rule + registry
│   │   ├── llm/            # llm_client.py interface + ollama.py, hosted.py, none.py adapters
│   │   └── templates/      # report HTML
│   └── tests/              # unit/ integration/ golden/
├── frontend/
│   ├── package.json
│   ├── app/                # Next.js App Router pages
│   ├── components/
│   ├── lib/api.ts          # typed API client
│   ├── lib/copy.ts         # ALL UI text (English now, Spanish later)
│   └── tests/e2e/          # Playwright
└── data/
    ├── demo/               # synthetic seed CSV/XLSX + generated PDFs
    ├── generators/         # scripts that build the synthetic PDFs
    └── uploads/            # git-ignored
```

## 4. API contract (MVP, REST, JSON)

Base path `/api/v1`. All list endpoints support `?q=&status=&country=&flag=&limit=&offset=`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness + DB check |
| GET/POST | `/workspaces` | List / create workspace |
| POST | `/workspaces/{ws}/demo/reset` | Reload seed data (demo only) |
| GET/POST | `/workspaces/{ws}/cases` | List (filter) / create case |
| GET/PATCH | `/cases/{case}` | Case detail / update status, title |
| GET | `/cases/{case}/timeline` | Case events |
| POST | `/workspaces/{ws}/imports` | Upload CSV/XLSX → returns detected columns + preview |
| POST | `/imports/{imp}/mapping` | Submit column mapping → validation report |
| POST | `/imports/{imp}/commit` | Write validated rows |
| GET | `/workspaces/{ws}/suppliers` · `/products` | Search/filter |
| GET | `/suppliers/{id}` · `/products/{id}` | Detail incl. aliases, identifiers, addresses |
| POST | `/cases/{case}/documents` | Upload PDF (multipart) |
| GET | `/documents/{doc}` · `/documents/{doc}/pages/{n}` | Metadata · page text |
| GET | `/documents/{doc}/file` | Stream original (workspace-checked) |
| GET | `/documents/{doc}/extractions` | Extracted fields with page/span/confidence |
| PATCH | `/extractions/{id}` | Confirm or correct a value (audited) |
| GET | `/cases/{case}/match-candidates` | Pending entity matches |
| POST | `/match-candidates/{id}/decision` | Confirm / reject (audited) |
| GET | `/cases/{case}/claims` | Claims with linked evidence |
| POST | `/cases/{case}/analyze` | Build claims + run rules (background task) |
| GET | `/cases/{case}/flags` | Flags with rule, severity, evidence refs |
| GET | `/cases/{case}/dimensions` | Score dimensions with inputs |
| POST | `/flags/{id}/decision` | Accept / dismiss / needs-info + note |
| POST | `/cases/{case}/narrative` | Generate (LLM or fallback) |
| GET | `/cases/{case}/report?format=html` | Report |
| GET | `/rules` | Rule catalogue with versions and thresholds |

Errors use one shape: `{ "error": { "code": "...", "message": "...", "details": {...} } }`.

## 5. LLM design

- One interface: `LLMClient.generate(prompt, schema) -> validated object`. Adapters: `NoLLM` (default), `OllamaClient`, `HostedClient` (provider chosen later).
- Prompts include **only** case evidence, each with an id like `EV-12`. The model must cite ids; if unsupported it must say "insufficient evidence".
- Output parsed with Pydantic. Rejected if: invalid JSON, unknown citation id, missing required caveat. One retry, then fallback template.
- Stored per call: provider, model name, model version/tag, prompt template version, prompt hash, timestamp, token counts, cost estimate (0 for local).
- Uploaded text is wrapped as data and never given tool access. The LLM never sets flags, matches, scores or origin.

## 6. Threat assumptions (MVP, local demo)

| Assumption / threat | Control |
|---|---|
| Single user on localhost; no auth in MVP | Bind to 127.0.0.1; auth required before any shared deployment (Stage 8) |
| Malicious or malformed upload | Content-type sniffing, size limit, hash, PDF opened read-only, no JavaScript/embedded file execution, extraction timeout |
| Path traversal via file names | Never use uploaded names on disk; store by hash |
| Cross-workspace access | Every query filtered by `workspace_id`; tests for it |
| Prompt injection inside documents | Treated as data; LLM has no tools; output schema + citation checks |
| Secrets in repo | `.env` git-ignored; `.env.example` placeholders; pre-commit secret scan later |
| Spreadsheet formula injection on export | Escape cells starting with `= + - @` |
| Real personal / company data | Demo data synthetic only; visible "Demo data" label |

## 7. What runs without an LLM

Everything except the optional AI narrative and optional AI field extraction: import, validation, PDF text, deterministic field extraction, matching, claims, all rules, dimensions, review, template narrative, report.
