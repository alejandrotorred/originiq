# Stage 0 — summary and approval checklist

**Date:** 2026-12-05 · **Status:** waiting for owner approval · **No production code written.**

## Read in this order

1. [01-research-roles.md](01-research-roles.md) — 11 real postings, task → automation map
2. [02-competitors-and-gap.md](02-competitors-and-gap.md) — 7 vendors, honest gap
3. [03-prd.md](03-prd.md) — scope, 9 rules, user flows, acceptance criteria, risks
4. [04-architecture.md](04-architecture.md) — diagram, folders, API contract, LLM design, threats
5. [05-data-model.md](05-data-model.md) — tables, data dictionary, demo dataset plan
6. [06-costs-and-tools.md](06-costs-and-tools.md) — free tools and cost risks
7. [../DECISIONS.md](../DECISIONS.md) · [../ROADMAP.md](../ROADMAP.md) · [../TASKS.md](../TASKS.md) · [interview-prep.md](interview-prep.md)

## Five things to know

1. **Evidence supports the scope.** Junior postings most often ask for data accuracy, exception investigation and audit-ready records. The MVP automates those. Classification and FTA work need legal skill, so they stay out.
2. **The gap is narrower than the brief implies.** Thomson Reuters ONESOURCE FTA Management already collects supplier origin certificates. OriginIQ is positioned as the analyst's investigation and reconciliation layer, not a new market.
3. **Your laptop shapes the design.** 5.8 GB RAM → native PostgreSQL (no Docker), no local LLM by default.
4. **Time is the biggest risk.** About 20–25 working days to a full MVP. A smaller "showable" milestone exists at the end of Stage 5.
5. **Supplier-risk roles are not verified.** No live posting could be opened, so Module E stays future work.

## Decisions I need from you

| # | Decision | My recommendation |
|---|---|---|
| D-006 | PDF library + project licence | pdfplumber (MIT) + MIT licence |
| D-004 | Install PostgreSQL natively on Windows | Yes |
| D-001 | Next.js frontend vs lighter FastAPI-rendered pages | Next.js (you know it; better portfolio signal) |
| — | Approve move to Stage 1 | — |
