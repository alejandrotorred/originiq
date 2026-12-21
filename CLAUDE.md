# CLAUDE.md — OriginIQ

Source of truth: `docs/MASTER_BRIEF.md` (§21 is the operating protocol). At the start of a session read only `docs/00-stage0-summary.md` and the open items in `TASKS.md` (search for `[ ]`, then read just the section you need; most of that file is finished work). Open `DECISIONS.md` or `MASTER_BRIEF.md` only when a task needs them, and read just the relevant part (search first, then read those lines).

## Working rules
- English for all code, docs and replies (owner may write in Spanish; answer in English unless asked). UI text: English plus a Spanish version in `frontend/lib/copy.ts`; add every new string to both (D-039).
- Plain, simple English; the owner is learning to code. Explain important code paths so the owner can defend them in an interview.
- Work stage by stage (see `ROADMAP.md`). After each stage: what changed, how to run, tests run, limits, next stage. Ask before moving to the next stage.
- Keep `DECISIONS.md`, `ROADMAP.md`, `TASKS.md`, `CHANGELOG.md` current. Add tests with every feature.
- Ask before installing new tools, creating accounts, `git push`, or anything that could cost money. No paid services by default.
- Never commit `.env`. Never use real company, customer or personal data. Show "Demo data" in the UI.
- `docs/interview-prep.md`: only claims backed by implemented code and measured results.

## Technical rules
- Business logic in `backend/app/services` and `backend/app/rules`; API routes stay thin.
- All LLM calls go through `backend/app/llm` (one interface; `none` is the default). Validate every LLM output against a schema; cite only supplied evidence.
- The system never sets a legal (established) origin; only a human review decision can.
- Every flag stores rule id, rule version and evidence references.
- All UI text in `frontend/lib/copy.ts`; display name in one place (`APP_DISPLAY_NAME` backend, `APP_NAME` frontend).
- Owner laptop: 5.8 GB RAM. Native PostgreSQL 17, no Docker; no local LLM by default.

## Commands
- Backend: `cd backend; uv run pytest; uv run ruff check .; uv run ruff format --check .`
- Frontend: `cd frontend; npm run lint; npx tsc --noEmit`
- Dev servers: `.claude/launch.json` (`backend`, `frontend`).
