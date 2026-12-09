# ROADMAP

Sized for the owner's time: about **2 free days per week + short mornings**. Estimates are rough "working days", not calendar dates. Each stage ends with something runnable and a short report (what changed, how to run, tests, limits, next).

| Stage | Goal | Done when | Est. days |
|---|---|---|---|
| **0** Discovery | Research + planning pack | Owner approves docs in `docs/` | done ✅ |
| **1** Foundation ✅ | Repo, README, licence, `.gitignore`, `.env.example`, uv backend skeleton with `/health`, Next.js skeleton, Pytest + CI on GitHub Actions, native Postgres connected | `uv run pytest` passes in CI; health page shows DB OK | 2 |
| **2** Data foundation ✅ | Schema + Alembic migrations; CSV/XLSX import with mapping, validation, preview; synthetic suppliers/products seed | Import seed files through API; row errors reported with sheet/row | 3–4 |
| **3** Documents ✅ | Synthetic PDF generator; upload with checks; page-level text; deterministic field extraction with page/span/confidence; extraction review screen | Golden PDFs extract expected fields; reviewer can correct one | 3–4 |
| **4** Claims & matching ✅ | Normalisation, match candidates + confirm UI; claims + evidence builder | Case 2 shows separate HQ / ship-from / manufacturing / declared values with sources | 3 |
| **5** Rules & dashboard ✅ | R001–R009 with unit tests; dimensions; case dashboard; flag detail with evidence trace; review decisions; audit log | Golden test: each seeded case yields exactly its expected flags (AC5, AC6) | 3–4 |
| **6** LLM (optional) ✅ | `llm_client` + NoLLM fallback; one adapter; schema + citation checks; hallucination tests | AC7 passes with LLM off and on | 2–3 |
| **7** Report & demo ✅ | HTML report; demo reset; 5-minute demo script; screenshots; **benchmark**: manual vs assisted on the 3 synthetic cases (time, extraction success, flags found, unsupported-claim rate, corrections) | AC1–AC9 pass; benchmark numbers written in README with method | 2–3 |
| **8** Deploy (part 1 ✅) | Free-tier hosting after re-checking limits; auth before sharing; health checks, structured logs, rate limits (part 1 done: sign-in, logs, rate limits, isolated PDF parsing; part 2: Render + Neon + Vercel chosen, `render.yaml` ready, deploy pending) | Public demo link with "Demo data" label | 2 |
| **8.5** Design and navigation (next, before the public deploy; owner request 2026-12-09) | An elegant, modern interface that is easy to understand: a real home page, clear navigation between Today, Checklist, Cases, Documents, Import data and How it works, one consistent look on every screen. Steps: (1) review the current screens; (2) a short design direction for the owner to approve (colours, type, spacing, components); (3) build it screen by screen, folding in the usability fixes found in the practice session | Every screen uses the same design system; a first-time visitor understands what OriginIQ does and where to start in under a minute; EN + ES, desktop + phone, accessible contrast and keyboard use | 4–6 |
| **9** Daily use and small teams (9.1–9.2 ✅, 9.4 Excel round trip ✅, 9.3 and 9.5 next) | Document checklist with expiry, chase list + email drafts (never sent), batch check of many PDFs, Excel round trip (re-import with change preview, the person's own file back corrected), easy start without an ERP. Plan: `docs/07-daily-use-and-small-teams.md` (D-042) | An analyst or a small-company buyer sees what is missing or expiring across all suppliers and can export it | 7–11 |
| **10** Future | OCR, research agent with approved sources, HS research assistant, sanctions lists, multi-tier graph, Spanish for backend-made text (screens done, D-039), roles | Driven by feedback | — |

**Order:** Stage 8.5 (design) comes before Stage 8 part 2 (deploy): the public link is what recruiters see first.

**Minimum showable milestone (if time runs short):** end of Stage 5 on one golden case, run from the command line + simple dashboard. That already demonstrates ingestion, provenance, matching, rules and explainability.
