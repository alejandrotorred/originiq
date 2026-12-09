# 05 — Data model and data dictionary

**Status:** Stage 0 proposal · **Date:** 2026-12-05

## 1. Key ideas

- **A claim is not a fact.** `origin_claim` stores what someone *said*. A human `review_decision` can later mark it accepted; the system never does.
- **Evidence links claims to sources.** An `evidence_item` says "this page/row supports / contradicts / gives context to this claim".
- **Machine output and human decisions live in different tables.** Nothing a human decides overwrites what the machine produced.
- **Everything is scoped to a workspace** (`workspace_id` on every top-level table) so access rules are simple later.
- **Provenance everywhere:** source file, page or row, text span, extraction method, confidence, timestamps.

## 2. Entity-relationship overview

```mermaid
erDiagram
  WORKSPACE ||--o{ INVESTIGATION_CASE : has
  WORKSPACE ||--o{ SUPPLIER : has
  WORKSPACE ||--o{ PRODUCT : has
  SUPPLIER ||--o{ SUPPLIER_ALIAS : "known as"
  SUPPLIER ||--o{ SUPPLIER_IDENTIFIER : has
  SUPPLIER ||--o{ SUPPLIER_ADDRESS : has
  SUPPLIER ||--o{ FACILITY : operates
  PRODUCT ||--o{ PRODUCT_IDENTIFIER : has
  SUPPLIER ||--o{ SUPPLIER_PRODUCT_RELATIONSHIP : ""
  PRODUCT ||--o{ SUPPLIER_PRODUCT_RELATIONSHIP : ""
  INVESTIGATION_CASE ||--o{ DOCUMENT : contains
  DOCUMENT ||--o{ DOCUMENT_PAGE : has
  DOCUMENT ||--o{ DOCUMENT_EXTRACTION : yields
  INVESTIGATION_CASE ||--o{ ORIGIN_CLAIM : evaluates
  ORIGIN_CLAIM ||--o{ EVIDENCE_ITEM : "supported/contradicted by"
  EVIDENCE_ITEM }o--|| SOURCE_RECORD : "points to"
  INVESTIGATION_CASE ||--o{ ENTITY_MATCH_CANDIDATE : has
  INVESTIGATION_CASE ||--o{ RISK_FLAG : raises
  RULE_DEFINITION ||--o{ RISK_FLAG : triggers
  RISK_FLAG ||--o{ FLAG_EVIDENCE : cites
  INVESTIGATION_CASE ||--o{ CASE_EVENT : timeline
  INVESTIGATION_CASE ||--o{ REVIEW_DECISION : has
  INVESTIGATION_CASE ||--o{ NARRATIVE : has
```

## 3. Tables — MVP vs later

**MVP (build in Stages 2–5):** `workspace`, `app_user` (one seeded demo user), `investigation_case`, `supplier`, `supplier_alias`, `supplier_identifier`, `supplier_address`, `product`, `product_identifier`, `supplier_product_relationship`, `import_batch`, `source_record`, `document`, `document_page`, `document_extraction`, `entity_match_candidate`, `origin_claim`, `evidence_item`, `rule_definition`, `risk_flag`, `flag_evidence`, `review_decision`, `case_event`, `narrative`, `audit_log`.

**Later:** `facility` (Stage 4 if time, else later), `bom_line` as its own table (MVP stores BOM lines as extraction rows), research sources, monitoring, user roles.

> I added four tables not in the brief: `import_batch` (one spreadsheet upload), `document_page` (page-level text for provenance), `flag_evidence` (many-to-many flag ↔ evidence) and `narrative` (stored LLM/template outputs with model metadata). Reason: each makes provenance queryable instead of hidden in JSON.

## 4. Data dictionary (main columns)

Common columns on every table: `id` (UUID), `created_at`, `updated_at`. Workspace-scoped tables also have `workspace_id`.

### investigation_case
| Column | Type | Notes |
|---|---|---|
| title | text | |
| status | enum | `open`, `in_review`, `needs_info`, `closed` |
| supplier_id / product_id | FK, nullable | Subject of the case |
| check_date | date | Date used for freshness rules |
| jurisdiction | text, nullable | e.g. "EU", "US" — context only |
| created_by | FK app_user | |

### supplier / supplier_alias / supplier_identifier / supplier_address
| Table.column | Type | Notes |
|---|---|---|
| supplier.legal_name | text | As given |
| supplier.normalized_name | text | Lowercase, no punctuation or legal suffix; indexed |
| supplier.hq_country | char(2) | ISO 3166-1 alpha-2 |
| supplier.role | enum | `manufacturer`, `trader`, `distributor`, `unknown` |
| supplier_alias.alias / normalized_alias | text | Spelling variants |
| supplier_identifier.scheme / value | text | e.g. `VAT`, `DUNS`, `EORI`, `internal` |
| supplier_address.type | enum | `registered`, `operating`, `ship_from`, `facility` |
| supplier_address.country | char(2) | |

### product / product_identifier / supplier_product_relationship
| Column | Type | Notes |
|---|---|---|
| product.name, description | text | |
| product.hs_code_declared | text, nullable | **As declared by a source**; never computed |
| product_identifier.scheme / value | text | `SKU`, `MPN`, `GTIN`, `customer_part` |
| relationship.relation | enum | `manufactures`, `sells`, `distributes` |
| relationship.source_record_id | FK | Where this link came from |

### import_batch / source_record
| Column | Type | Notes |
|---|---|---|
| import_batch.file_name, sha256, kind | text | `suppliers`, `products`, `relationships` |
| import_batch.mapping | JSONB | Column mapping used |
| import_batch.validation_report | JSONB | Row errors |
| source_record.kind | enum | `spreadsheet_row`, `document_page`, `manual_entry` |
| source_record.import_batch_id / document_id | FK, nullable | |
| source_record.locator | JSONB | `{sheet, row}` or `{page, start, end}` |
| source_record.retrieved_at | timestamptz | |

### document / document_page / document_extraction
| Column | Type | Notes |
|---|---|---|
| document.doc_type | enum | `invoice`, `origin_declaration`, `origin_certificate`, `tech_sheet`, `bom`, `packing_list`, `other` |
| document.file_path, sha256, mime, size_bytes, page_count | | Stored by hash |
| document.document_date, valid_from, valid_to | date, nullable | From extraction, confirmed by human |
| document_page.page_number, text | int, text | Extracted text; treated as untrusted |
| extraction.field_name | text | e.g. `declared_origin`, `manufacturer_name`, `part_number` |
| extraction.raw_value / normalized_value | text | |
| extraction.page_number, span_start, span_end | int | Provenance |
| extraction.method | enum | `rule`, `llm`, `manual` |
| extraction.confidence | numeric(3,2) | |
| extraction.review_status | enum | `pending`, `confirmed`, `corrected`, `rejected` |

### entity_match_candidate
| Column | Type | Notes |
|---|---|---|
| left_type/left_id, right_type/right_id | | e.g. document mention ↔ supplier |
| method | enum | `exact_id`, `normalized_name`, `similarity` |
| score | numeric | |
| features | JSONB | Why it matched (shared ID, name similarity, same country) |
| status | enum | `pending`, `confirmed`, `rejected` |

### origin_claim
| Column | Type | Notes |
|---|---|---|
| case_id, product_id, supplier_id | FK | |
| claim_type | enum | `hq_country`, `operating_country`, `ship_from_country`, `manufacturing_country`, `declared_origin` |
| value | text | ISO country code (or manufacturer name for `manufacturer` claims) |
| asserted_by | text | Party that made the statement (e.g. supplier name) |
| asserted_on | date, nullable | Document date |
| jurisdiction / framework | text, nullable | If the document names one |
| origin_kind | enum, nullable | Declared origins only (D-048): `non_preferential`, `preferential`, `not_stated` |
| preference_agreement | text, nullable | Agreement a preferential statement names, as printed (D-048) |
| source_record_id | FK | Exactly one primary source |
| status | enum | `unreviewed`, `accepted`, `disputed` (set only via review_decision) |

> `established_origin` is deliberately **not** a claim type. It exists only as a reviewer decision with jurisdiction, framework and date.

### evidence_item
| Column | Type | Notes |
|---|---|---|
| claim_id | FK | |
| source_record_id | FK | |
| relation | enum | `supports`, `contradicts`, `context` |
| excerpt | text | Short text span |
| created_by | enum | `system`, `user` |

### rule_definition / risk_flag / flag_evidence
| Column | Type | Notes |
|---|---|---|
| rule.rule_id | text | `R001`… |
| rule.version | text | Bumped on logic change |
| rule.enabled, params | bool, JSONB | Thresholds (e.g. `max_age_months: 12`) |
| flag.rule_id, rule_version | | Copied at creation time |
| flag.severity | enum | `info`, `low`, `medium`, `high` |
| flag.explanation | text | Generated from a template, not an LLM |
| flag.suggested_action | text | |
| flag.subject (supplier/product/case ids) | FK | |
| flag.dimension | enum | Which score dimension it affects |
| flag.status, resolved_reason | enum | `open` / `resolved`; reason `data_changed`, `document_removed`, `rule_disabled`, `rule_changed` (D-046) |
| flag_evidence.flag_id, source_record_id / evidence_item_id | FK | At least one per flag (enforced in tests) |

### review_decision / case_event / narrative / audit_log
| Column | Type | Notes |
|---|---|---|
| review_decision.target_type / target_id | | flag, claim, extraction, match, case (analyst's conclusion, D-047) |
| review_decision.decision | enum | `accept`, `dismiss`, `needs_info`, `correct`, `establish_origin` |
| review_decision.note, decided_by, decided_at | | |
| review_decision.payload | JSONB | e.g. `{country, jurisdiction, framework, effective_date}` for `establish_origin`; for a flag: `{rule_version, inputs, evidence}` as the person saw it (D-046) |
| case_event.type, payload | | Timeline entries |
| narrative.method | enum | `llm`, `template` |
| narrative.provider, model, model_version, prompt_version, prompt_hash, tokens_in/out, cost_estimate | | Reproducibility |
| narrative.content, citations | text, JSONB | |
| audit_log.actor, action, entity_type, entity_id, before, after | | Append-only |

## 5. Synthetic demo dataset plan

- Fictional world: invented company names and addresses (checked so they do not match real firms on a simple web search), real ISO country codes.
- 10 suppliers (manufacturers, traders, one distributor), 25–30 products, aliases with spelling variants, some missing IDs.
- PDFs generated by a script (reportlab — BSD licence) from templates, so layouts are known and extraction is testable.
- **Three scripted cases** with known answers ("golden cases"):
  1. *Clean case* — all evidence consistent → only info flags.
  2. *Trader confusion* — Irish trader, HQ IE, ships from NL, certificate names a different manufacturer in VN; old declaration → R003, R004, R006, R008.
  3. *Conflicting paperwork* — invoice says DE, declaration says CN, part numbers differ, BOM missing component origins → R002, R005, R007.
- Every page and screen shows **"Demo data — fictional"**.
