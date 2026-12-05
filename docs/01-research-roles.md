# 01 — Analyst role research

**Status:** Stage 0 deliverable · **Accessed:** 2026-12-05 · **Author:** Claude Code (research), for owner review

## Method

- Sources: public job pages only (Indeed listings via its job-search API, company/recruiter pages). No LinkedIn scraping.
- Every posting below was **opened and read in full**. Search-engine snippets that could not be opened are not counted.
- Many links from earlier searches were dead (404/410), blocked (403) or behind a bot check. I left them out.
- Paraphrased, not copied. Dates are the "posted on" date the source showed.
- Indeed links are short redirect links (`to.indeed.com/...`). They may expire when the job closes.

## Postings read (11)

| # | Title | Employer | Location | Seniority / experience | Posted | Link |
|---|---|---|---|---|---|---|
| J1 | Trade Compliance Analyst | Gateway Recruiting (recruiter) | Grand Rapids, MI, US | 3–7 yrs | n/a (listing closed) | [wayup.com](https://www.wayup.com/i-j-Trade-Compliance-Analyst-Gateway-Recruiting-176304645795818/) |
| J2 | Trade Compliance Analyst | Sherwin-Williams | Cleveland, OH, US | 1 yr required, 3 preferred | 2024-04-17 (expired) | [diversityjobs.com](https://diversityjobs.com/career/7807439/Trade-Compliance-Analyst-Ohio-Cleveland) |
| J3 | Compliance Specialist – Global Trade Management | Ashley Furniture | Arcadia, WI, US | 2 yrs admin; HTS preferred | 2026-10-09 | [indeed](https://to.indeed.com/aa6mtq79czyt) |
| J4 | Trade Compliance Coordinator | Amphenol IPC | Endicott, NY, US | **Entry level**, will train | 2026-12-04 | [indeed](https://to.indeed.com/aas2hpbdcrr7) |
| J5 | Customs and Trade Compliance Coordinator | Graco | Maasmechelen, Belgium¹ | Bachelor's or experience | 2026-09-28 | [indeed](https://to.indeed.com/aalylwx7tvtg) |
| J6 | Compliance Data Analyst | Kyocera AVX | Dallas, TX, US | 2–5 yrs | 2026-12-03 | [indeed](https://to.indeed.com/aatkxxz8vcc6) |
| J7 | Supply Chain Analyst | Bio-Techne | Dublin, Ireland | 2–4 yrs; €32.3k–51.7k | 2026-09-01 | [indeed](https://to.indeed.com/aa7k4yjl4psv) |
| J8 | Supply Chain Analyst | Hartley People (client not named) | Waterford, Ireland | 3+ yrs | 2026-10-27 | [indeed](https://to.indeed.com/aaq7tl4dmfqt) |
| J9 | Procurement Operations Analyst | Costa Coffee | St Albans, UK | Not stated | 2026-12-02 | [indeed](https://to.indeed.com/aagxwdx8hsjn) |
| J10 | Procurement Analyst | Post Holdings | St. Louis, MO, US | **Early career**, 1–3 yrs | 2026-12-04 | [indeed](https://to.indeed.com/aax7jtjmwldp) |
| J11 | Internship, Supply Chain Analyst (Summer 2027) | Pivotal | Palo Alto, CA, US | Student | not shown | [lever.co](https://jobs.lever.co/pivotal/711d6c44-a1f9-4ab4-943f-b6e8d53194be) |

¹ Indeed labels the location "Belgium, WI". The posting text describes Graco's European HQ in Maasmechelen, Belgium.

**Excluded after reading:** Viatris Supply Chain Business Analyst, Dublin (6+ yrs, planning-system role, off-topic); Cpl Trade Operations Analyst (financial trade settlement, not goods trade).

**Coverage gap — Supplier Risk Analyst:** I could not open a single live posting with this title (BNP Paribas and Hays links returned 404/410; Indeed returned none in IE/UK/US). Search snippets suggest the role covers sanctions/PEP/adverse-media checks, onboarding due diligence, and tools such as D&B, LexisNexis and Refinitiv, but **this is unverified** and I do not use it to justify MVP features. Module E (supplier risk) stays a future module.

## What the postings ask for (recurring tasks)

| Recurring task | Seen in | How often |
|---|---|---|
| Keep supplier / product / master data accurate; clean it up | J7, J8, J9, J10, J11 | 5/11 |
| Investigate exceptions and inconsistencies; find root cause | J6, J7, J8, J10 | 4/11 |
| Keep records audit-ready (logs, files, documentation) | J1, J2, J4, J5, J6, J8 | 6/11 |
| Collect / maintain **certificates of origin** from suppliers | J1, J2, J4 | 3/11 |
| Country-of-origin determination or segregation | J1, J5 | 2/11 |
| HS/HTS classification of products | J1, J2, J3, J5 | 4/11 |
| Free-trade-agreement eligibility (e.g. USMCA) | J1, J2, J3 | 3/11 |
| Sanctions / export-restriction risk awareness | J4 | 1/11 |
| Build recurring reports / dashboards | J6, J7, J9, J10, J11 | 5/11 |
| Process documentation (SOPs, work instructions) | J7, J8, J10 | 3/11 |
| Look for automation / standardisation opportunities | J7, J9, J10 | 3/11 |

**Tools named:** Excel (almost all), Power BI (J6, J7, J9, J11), ERP systems (Dynamics 365: J7, J9; SAP/Oracle: J1, J6; Epicor: J11), US CBP ACE portal (J1), customs software (J5). **Implication:** CSV/XLSX in and out is not optional. Analysts live in spreadsheets.

## Task → automation map

| Manual task | Input | Possible automation | Human decision still needed | Module | Skill shown |
|---|---|---|---|---|---|
| Clean supplier/product master data | XLSX/CSV exports from ERP | Schema mapping, validation, name/ID normalisation, duplicate detection | Merge or not merge two suppliers | **MVP** A | Data engineering, entity resolution |
| Collect and check certificates of origin | PDF certificates, supplier declarations | Text extraction, field extraction with page reference, expiry check | Accept the document as valid evidence | **MVP** B, C | Document processing, provenance |
| Reconcile documents vs records | Invoice, certificate, tech sheet, BOM, master data | Field-by-field comparison; deterministic rules raise flags | Which source is right when they disagree | **MVP** B | Rules engine, explainability |
| Investigate exceptions / root cause | Flags, records | Flag explains rule, inputs and evidence; suggested next action | Final root cause and action | **MVP** F | Product thinking, UX |
| Keep audit-ready records | All of the above | Audit log, case timeline, exportable report | Sign-off | **MVP** F | Audit design |
| Report status to managers | Case data | Case report export; later dashboards | Interpretation | MVP (report) / later G | Reporting |
| HS classification | Product description, tech sheet | Research help with cited sources only | **Always** the classification itself | Later D | LLM with guardrails |
| FTA eligibility | BOM, rules of origin, values | Out of scope for MVP | Always | Later D | — |
| Sanctions / restricted-party checks | Supplier names | Screening against official lists, later | Match confirmation | Later E | — |

## Conclusions for the product

1. The **most common** junior work is data accuracy, exception investigation and audit-ready records. That is exactly what the MVP automates, and it does not need legal judgement.
2. Origin-certificate work is real but specialised (3/11). It is the product's **differentiator**, not its whole value.
3. Classification and FTA work appear often but need legal expertise. Keeping them out of the MVP is supported by the evidence, not only by caution.
4. Two postings are explicitly entry level (J4, J10) and value "identify inconsistencies", "ask questions", "data cleansing" and "automation". A project that does these visibly is good CV evidence for the owner's target roles.
