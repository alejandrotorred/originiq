# 06 — Tools, free use, and cost risks

**Status:** Stage 0 · **Date:** 2026-12-05 · Licence facts are from my knowledge as of mid-2026; re-check each licence page before Stage 1 installs.

## Owner's machine (checked 2026-12-05)

- RAM **5.8 GB**, AMD Ryzen 3 5300U, Windows 10 Home.
- Installed: Python 3.13, uv, Node.js. **Not installed:** Docker, PostgreSQL, Ollama.
- Consequence: Docker Desktop + Postgres container + Next.js dev server + FastAPI would be tight on memory. A local LLM that writes useful case narratives (7–8B parameters) needs more RAM than this machine has free. Small 1–3B models may run but quality will be weak.

## Free tools (Phase 1: €0)

| Tool | Purpose | Cost | Note |
|---|---|---|---|
| Python, uv | Backend language, package manager | Free, open source | Already installed |
| FastAPI, Pydantic, SQLAlchemy, Alembic | API, validation, ORM, migrations | Free (MIT/BSD) | |
| Pandas, openpyxl | CSV/XLSX | Free (BSD/MIT) | |
| PyMuPDF | PDF text with page positions | Free under **AGPL-3.0** (commercial licence otherwise) | Fine for a public open-source repo; see D-006 |
| pypdf / pdfplumber | Alternative PDF libraries | Free (BSD / MIT) | Weaker layout info than PyMuPDF, but permissive licence |
| reportlab | Generate synthetic PDFs | Free (BSD) | |
| rapidfuzz or scikit-learn | Name similarity | Free (MIT / BSD) | rapidfuzz is lighter for string matching |
| Jinja2 | Report HTML | Free (BSD) | |
| PostgreSQL | Database | Free, open source | Native Windows installer, no Docker (D-004) |
| Next.js, TypeScript | Frontend | Free (MIT/Apache) | Owner already uses them |
| Pytest, Playwright | Tests | Free | Playwright downloads browsers (~hundreds of MB disk) |
| GitHub + GitHub Actions | Repo + CI | Free for public repos | Owner's other repo is already public |
| Ollama | Optional local LLM | Free (MIT) | Not recommended on 5.8 GB RAM; keep adapter, off by default |

## Things that could cost money (flag before use)

| Item | When it could cost | Policy |
|---|---|---|
| **Hosted LLM API** (Anthropic, OpenAI, Google, etc.) | Any metered call | Off by default; opt-in per environment; show estimated + actual cost; budget cap in config |
| Free LLM tiers (e.g. Google Gemini free tier, which the owner already uses elsewhere) | Free tiers change; free-tier data may be used by the provider to improve products | Synthetic data only; check terms at the time; never core to the workflow |
| Backend hosting (FastAPI) | Always-on servers usually cost; free tiers sleep or cap | Stage 8 only, after local MVP passes tests |
| Hosted PostgreSQL | Beyond free storage/compute limits | Stage 8; a free tier is enough for a demo |
| File/object storage | Large uploads in the cloud | Local disk in MVP |
| Managed OCR services | Per page | Deferred; only if synthetic PDFs prove OCR is needed |
| Domain name | Yearly fee | Not needed; use the host's free subdomain |
| Claude Code | Separate development cost on the owner's plan | Not a runtime dependency of OriginIQ |
| Docker Desktop | Free for personal use and small businesses, paid for large companies | Not needed (D-004) |

## Cost policy (from brief §17)

1. Phase 1: €0, local only.
2. Phase 2: free-tier demo deployment, after re-checking current limits.
3. Phase 3: pay only for a real need, with a monthly budget and alerts.
4. No paid LLM calls in core workflows by default.
