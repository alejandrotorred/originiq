# 03 — Product Requirements Document (PRD)

**Product:** OriginIQ (working name; display name kept in one config file) · **Version:** 0.1 draft · **Date:** 2026-12-05

## 1. Problem

A junior supply-chain or trade-compliance analyst receives a supplier spreadsheet, a product list and a folder of PDFs (invoice, certificate or declaration of origin, technical sheet, BOM). They must answer: *Is the origin claim for this product supported, by which documents, and what is missing or contradictory?* Today they do this by hand in Excel and email. It is slow, inconsistent, and hard to audit later. Research (doc 01) shows the most common junior tasks are data accuracy, exception investigation and audit-ready records.

## 2. Goal and pitch

"An evidence-first copilot that helps trade and supply-chain analysts investigate supplier and product origin, reconcile documents, surface compliance risks, and produce auditable case reports."

## 3. Users

- **Primary:** L1–L2 supply chain / procurement / trade compliance analyst.
- **Secondary:** senior reviewer (reads the report), hiring manager (runs the demo).

## 4. Principles (from brief, summarised)

Evidence before narrative · facts ≠ declarations ≠ inferences ≠ unknowns · provenance on every value · human decides · explain every flag · works without an LLM · provider-agnostic LLM · English first, localisation-ready · synthetic data only.

## 5. The six country concepts (must never be merged)

| Field | Meaning | Typical source |
|---|---|---|
| `hq_country` | Where the supplier is registered / headquartered | Supplier master |
| `operating_country` | Country of a supplier address or facility | Supplier master, invoice letterhead |
| `ship_from_country` | Where goods were exported/shipped from | Invoice, packing list |
| `manufacturing_country` | Where the product was made or processed | Tech sheet, facility record, BOM |
| `declared_origin` | Country of origin a party *states* | Certificate/declaration, invoice |
| `established_origin` | Origin under a named legal rule, jurisdiction and date | **Only** a human reviewer decision; never set by the system |

## 6. MVP scope

**In:** workspace + cases; CSV/XLSX import with mapping and validation; PDF upload with page-level text extraction (PyMuPDF or alternative, see D-006); field extraction with page/text-span references; supplier/product matching with human confirmation; origin claims and evidence model; 8–9 deterministic rules; case dashboard with flags and evidence trace; optional LLM narrative with deterministic fallback; HTML report (PDF via browser print); case timeline; audit log; search/filter; seeded synthetic dataset; unit + integration tests.

**Out (deferred):** OCR, HS classification, FTA eligibility, sanctions screening, web research agent, supplier portal/email, multi-tenant auth, graph database, Spanish UI, live regulatory feeds.

## 7. MVP rules (first set)

All rules are versioned Python functions with tests. Each produces zero or more flags.

| ID | Name | Fires when | Severity | Suggested action |
|---|---|---|---|---|
| R001 | Missing origin declaration | Product in case has no `declared_origin` claim from any document | High | Request certificate/declaration from supplier |
| R002 | Conflicting declared origins | Two or more documents declare different origins for the same product | High | Ask supplier to explain; check which document is current |
| R003 | Origin possibly inferred from supplier country | Only `declared_origin` source is supplier master data AND it equals `hq_country`, with no manufacturing evidence | Medium | Obtain manufacturing evidence; do not treat HQ country as origin |
| R004 | Manufacturer mismatch | Manufacturer named on certificate ≠ manufacturer on invoice/tech sheet/master (after normalisation) | High | Confirm manufacturer vs intermediary |
| R005 | Product identifier mismatch | Part number / SKU on a document does not match the product record it is linked to | Medium | Confirm document refers to this product |
| R006 | Expired or stale document | Declaration `valid_to` < check date, or document older than configured age (default 12 months) | Medium | Request current declaration |
| R007 | Incomplete BOM | BOM lines missing component origin, quantity or supplier, or BOM has no lines | Low/Medium | Request completed BOM |
| R008 | Ship-from differs from declared origin, no manufacturing evidence | `ship_from_country` ≠ `declared_origin` and no `manufacturing_country` evidence | Low (info) | Normal for transit; verify manufacturing location |
| R009 | Unreviewed low-confidence extraction | A field used by any rule has extraction confidence below threshold and no human confirmation | Low | Review the extracted value |
| R010 | Recorded origin not backed by any document | Product master data records an origin, documents declare origins, and none declares the recorded one; silent when R003 fires (D-045) | High | Check which is right: correct the product data or ask the supplier |
| R011 | Made in one country, declared as another | Documents declare one origin, a manufacturing site is known, and no site is in the declared country; can be correct, never decides (D-049) | Medium | Ask where the last substantial processing happens; keep the answer with the case |

Rule thresholds live in a config table, not in code constants.

## 8. Score dimensions (no single composite score in MVP)

| Dimension | How computed (MVP) |
|---|---|
| Evidence completeness | Share of required evidence types present for the case (declaration, invoice, tech sheet, BOM, manufacturer identity) |
| Data consistency | Number and severity of conflict flags (R002, R004, R005) |
| Supplier identity confidence | Match method (exact ID / normalised name+address / human-confirmed / unresolved) |
| Document freshness | Ages and validity windows of the documents |
| Origin-claim conflict level | Distinct declared origins and their sources |

Each shows its inputs and limits in the UI.

## 9. User flows

### Flow A — Investigate a case (core)

```mermaid
flowchart TD
  A[Open demo workspace] --> B[Create case: pick supplier + product]
  B --> C[Upload CSV/XLSX supplier & product data]
  C --> D[Map columns, see validation errors, preview rows]
  D --> E[Upload PDFs: invoice, declaration, tech sheet, BOM]
  E --> F[System extracts text per page and candidate fields]
  F --> G[Analyst reviews extracted fields; corrects low-confidence ones]
  G --> H[Analyst confirms or rejects supplier/product matches]
  H --> I[System builds claims + evidence and runs rules]
  I --> J[Case dashboard: dimensions + flags]
  J --> K[Open a flag: rule, inputs, evidence, page preview]
  K --> L[Analyst records decision: accept / dismiss / needs info + note]
  L --> M[Generate narrative: LLM if configured, else template]
  M --> N[Edit and export report HTML / print to PDF]
```

### Flow B — Trace a flag to its source
Dashboard → flag → rule description + version → each evidence item → document page with highlighted text span → back.

### Flow C — Run without an LLM
Same as A; step M uses a deterministic template built from structured findings. The UI shows "Narrative generated without AI".

### Flow D — Demo reset
Reviewer clicks "Reset demo data" → seed dataset reloads → three ready-made cases with known flags.

## 10. MVP acceptance criteria (from brief §16, made testable)

| # | A reviewer can… | Test |
|---|---|---|
| AC1 | Open a demo workspace labelled "Demo data" | Playwright: label visible on every page |
| AC2 | Upload a supplier/product spreadsheet and ≥2 document types | Integration test with seed files |
| AC3 | See extracted fields and confirm/correct matches | Playwright: confirm one match, correct one field |
| AC4 | Open a case for a selected product/supplier | API + UI test |
| AC5 | See ≥3 meaningful flags on a seeded case | Seed case "Case 1" yields exactly the expected flag set (golden test) |
| AC6 | Open each flag and trace it to source data / document page | Every flag has ≥1 evidence ref with document id + page; test asserts this |
| AC7 | Read a narrative that cites only supplied evidence, or a deterministic fallback | Test: every citation id in narrative exists in case evidence; fallback test with LLM disabled |
| AC8 | Export a report | Report contains summary, claims, evidence, gaps, flags, sources, reviewer caveat |
| AC9 | Run automated tests and follow setup docs | Fresh clone → README steps → tests pass |

**Measurement rule:** no accuracy or time-saving claim until the benchmark in ROADMAP Stage 7 is run on synthetic cases.

## 11. Non-functional requirements

- Upload limits: PDF ≤ 10 MB, XLSX/CSV ≤ 5 MB (configurable); type checked by content, not only extension.
- All extracted text treated as untrusted; never executed or followed as instructions.
- Every edit and review decision written to `audit_log`.
- UI strings centralised (one copy file) for later Spanish.
- Runs on a 6 GB RAM Windows laptop (owner's machine).

## 12. Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| **Scope too big for available time** (2 days/week + short mornings, beginner) | High | High | Thin vertical slice first (Stage 2–5 on one seeded case); cut UI polish before cutting tests |
| Low RAM (5.8 GB) makes Docker + Next.js + local LLM slow | High | Medium | Native PostgreSQL, no Docker; no local LLM by default (D-004, D-008) |
| PDF extraction fails on real layouts | Medium | Medium | MVP uses generated synthetic PDFs with a known layout; label as limitation; OCR later only if needed |
| Entity matching wrong | Medium | High | Deterministic + human confirmation; never auto-merge ambiguous |
| Being read as legal advice | Low | High | Disclaimer on every case screen and report; `established_origin` human-only |
| LLM hallucination | Medium | Medium | Schema validation, citation check, fallback, store prompt/model metadata |
| Prompt injection via uploaded PDFs | Medium | Medium | Text passed as data with delimiters; LLM has no tools; outputs validated |
| PyMuPDF AGPL licence | Certain | Low (open source repo) | Keep repo public under AGPL-compatible terms, or use pypdf/pdfplumber (D-006) |
| Free tiers change | Medium | Low | No hosting until local MVP done; re-check terms at Stage 8 |
| Overclaiming in interviews | Medium | High | `interview-prep.md` answers only from implemented code and measured results |
