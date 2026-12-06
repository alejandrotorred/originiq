# Interview prep

**Rule:** answers describe only what is implemented and measured. Until then, each answer is marked **[PLANNED]** and must be rewritten from real code and results. Never claim a feature, metric or deployment that does not exist.

Status on 2026-12-06: Stages 1–7 and Stage 8 part 1 implemented (health API, schema, spreadsheet import with provenance, supplier/product search, PDF upload with page text, field extraction and review, cases with entity matching and origin claims, rules R001–R009 with flags, evidence trace, review decisions, case dashboard, optional LLM summary with citation checks, case report, demo reset, benchmark, sign-in, rate limits, JSON logs, isolated PDF parsing). Nothing is deployed yet. Answers below marked **[DONE]** are backed by code and tests.

---

**Why did you choose this problem?** [PLANNED]
I read 11 real analyst postings. The most common junior tasks were keeping supplier/product data accurate, investigating inconsistencies and keeping audit-ready records. Origin certificates appeared in trade roles. I built a tool for that recurring work. (Source: `docs/01-research-roles.md`.)

**Why not just use a chatbot?** [PLANNED]
A chatbot gives an answer without showing where it came from. Compliance needs every conclusion traced to a page or row, and the core checks must be repeatable. So rules are deterministic code; the LLM only writes a summary from evidence I give it, and the app works without it.

**How do you distinguish declared origin from verified origin?** [PLANNED]
Different fields. Six country concepts are stored separately. A declared origin is a claim with who said it and where. Established origin only exists as a human reviewer decision with jurisdiction, framework and date. The system cannot set it.

**How do you preserve provenance?** [DONE]
Every imported supplier, product, alias, identifier and address points to a `source_record` that stores the file name, sheet, row number and the raw row exactly as read; the import batch stores the file's SHA-256. Values are kept as given next to a normalised copy. Test: `tests/test_imports_api.py::test_full_demo_import_reports_row_errors_and_keeps_provenance` checks that supplier S-002 points to `suppliers.csv`, row 3, and that the raw value "Ireland" is kept while the stored code is IE. For PDFs, every extracted field stores the page number and the character span into that page's stored text, so `page.text[start:end]` is exactly the text it came from; `tests/test_doc_extract.py::test_every_span_points_at_the_exact_raw_text` checks this for all 57 fields in the 8 demo PDFs. The review screen highlights that span.

**How does the document reading work, and how sure is it?** [DONE]
pdfplumber reads the text of each page. Regex patterns look for known `Label: value` lines (and BOM lines) on the synthetic layouts. Each value gets a fixed, explained confidence: 0.95 understood, 0.90 one assumption, 0.70 ambiguous (a date like 10/05/2024), 0.40 not understood ("P.R. China"). Anything under 0.80 is marked for review. A reviewer can confirm, correct or reject; the machine's reading is never overwritten, corrections are validated (a country must become an ISO code) and every decision is in the audit log. Honest limit: this only works for layouts like my synthetic ones (D-019).

**How do you handle untrusted uploads?** [DONE]
The file must start with the PDF signature, size/page/text limits apply, encrypted PDFs are refused, and the file is saved under its SHA-256 hash, never under the uploaded name, so a name like `../../evil.pdf` cannot escape the folder (tested). Downloads are sent as attachments with `nosniff`. Page text is shown as plain text and only matched against patterns, never followed (D-018).

**How does your import handle messy spreadsheets?** [DONE]
Three steps: upload (parse + suggest a column mapping from header names and synonyms), validate (every row checked; errors block the row, warnings do not; each issue has sheet, row, column and value), commit (valid rows only, one transaction, audit-log entry). The demo files contain planted problems (listed in `data/demo/README.md`) — country names instead of codes, a duplicate code, a missing name, an invalid HS code, a wrong GTIN check digit, an unknown supplier — and tests assert each one is reported on the right row. I read every cell as text instead of using Pandas, so codes never lose leading zeros (D-013).

**How do you keep one customer's data away from another's?** [DONE; sign-in is one shared code]
Every table has a `workspace_id`; every URL contains the workspace and every query filters by it. A record from another workspace returns 404, and there is a test for it. Before sharing, every route except health needs a session token (D-032); it is one shared access code, not per-person accounts, so workspaces are not yet tied to users.

**How do you handle conflicting documents?** [DONE]
Both statements are kept as separate claims, each with its source (file, page, exact text). Each claim gets evidence links to the others of the same kind: "supports" if the value is the same, "contradicts" if not. In Case 3 the invoice says Germany and the declaration says China; both appear side by side marked "conflict". Rule R002 raises a high-severity flag listing both statements with their pages; the analyst accepts, dismisses (with a note) or asks for more information, and that decision is stored separately and audited. Before a person corrects the unreadable "P.R. China", the system shows R009 ("check this value") instead of guessing, so the conflict only appears once a human has confirmed what the document says.

**How do you match messy supplier names and part numbers?** [DONE]
Three methods, from strict to loose: identical identifier after removing spaces and dashes (the only automatic one), identical cleaned name (score 0.95), and similar text (difflib ratio at least 0.80, capped below 0.95 so it never outranks an identical name). Names are never merged automatically, because two companies can share a cleaned name. A near part number shows what differs ("document has extra 'B'"). Every confirm or reject is audited, and re-analysing keeps the decisions. Tested on the demo cases.

**Why not just use the supplier's country as the origin?** [DONE]
The head office, ship-from address, manufacturing site and declared origin are different things, so they are stored as different claim types. In Case 2 the seller is in Ireland, ships from the Netherlands, the certificate says Vietnam, and no document names a manufacturing site. The screen shows "no statement" there instead of guessing. No claim type can say the origin is established.

**How do you prevent LLM hallucinations?** [DONE; measured for the template only]
Evidence passed with ids; output must be JSON matching a schema; every cited id must exist; a country or rule id must appear in the cited items; "origin established" wording and a missing caveat are rejected; one retry then a template fallback; prompt and model versions stored. Tests use a scripted fake LLM that invents ids and countries. The benchmark re-checks every summary statement: 0 of 25 unsupported, but that is the template, which passes by construction. A real model has not been measured yet (no local model on my laptop).

**What runs without an LLM?** [DONE]
Everything except the optional AI narrative and optional AI field extraction.

**How do you evaluate extraction and discrepancy detection?** [DONE on synthetic data]
Three synthetic golden cases. For extraction, `data/demo/documents/expected_fields.json` lists all 58 expected fields (page, raw text, normalised value, confidence) and a test asserts an exact match for all 8 PDFs. For flags, a golden test fixes the answer key: Case 1 raises no flags, Case 2 exactly R003, R004, R006, R008, R009, and Case 3 (after the scripted correction) exactly R002, R005, R007. Another test checks that every flag has evidence and that document evidence points at a page and text span. The Stage 7 benchmark (`cli benchmark`) runs the whole flow on the three cases and scores it: 8 of 8 expected rule hits, 58 of 58 fields read exactly, 4 low-confidence fields sent to a person, 1 human correction. I say clearly that the extractor was written for these layouts, so this shows the pipeline works as designed, not real-world accuracy, and the manual-vs-assisted timing still needs a real reviewer with a stopwatch; I wrote the protocol but did not invent the number.

**How do the rules work, and why not an LLM?** [DONE]
Nine small Python functions. Each takes plain facts about a case (claims, document fields, match decisions, check date) and returns findings with evidence; no database, clock or AI inside, so each has unit tests with a few hand-made facts. Every flag stores the rule id and version, the values the rule used and where the evidence is (document, page, character span). Thresholds such as "documents older than 12 months are stale" live in a table, so they can change without code. The explanation is a fixed template with values filled in, so it can only say what the data says.

**What happens to a flag when the data changes?** [DONE]
Each finding has a fingerprint (rule + what it is about, e.g. one document). Re-analysis updates the existing flag and keeps the reviewer's decision; if the rule no longer fires, the flag is marked resolved rather than deleted, so the history stays visible.

**Why no single risk score?** [DONE]
The dashboard shows five separate views (evidence completeness, data consistency, supplier identity, document freshness, origin statements), each with its inputs and its limits. A single number would hide why a case looks risky and invite people to trust it more than the evidence allows.

**Biggest data-quality risks?** [PLANNED]
Name spelling variants, missing identifiers, intermediaries mistaken for manufacturers, stale declarations, and confusing HQ country with origin.

**What would change at production scale?** [PLANNED]
Authentication and roles, object storage, a job queue, OCR, monitoring, retention rules, real data sources with legal review, and evaluation on real (permitted) documents.

**What would you build next and why?** [PLANNED]
Decide from user feedback; likely OCR for scanned certificates and a research assistant restricted to approved official sources.

**Ethical and legal limits?** [PLANNED]
It does not make legal origin determinations, classify goods or file declarations. It shows a no-legal-advice notice. Demo data is fictional. Uploaded documents are treated as untrusted input.

**What did you learn from competitors?** [PLANNED]
Enterprise tools (e.g. Thomson Reuters ONESOURCE FTA Management) already handle supplier origin certificates. I did not compete; I built the investigation layer in front of those systems. (Source: `docs/02-competitors-and-gap.md`.)

**What is in the case report, and how do you keep it safe?** [DONE]
One HTML page from the backend: summary with citations, case facts, the five dashboard views, flags with rule version, evidence and decisions, every statement with supports/contradicts, the gaps still open, sources (file, type, hash), the rules that ran and the case history, with the reviewer caveat at top and bottom. It is built from the same data object as the case screen, so they cannot disagree. Document text is untrusted, so every value is HTML-escaped, and the response forbids scripts with a Content-Security-Policy; a test puts `<script>` in a case title. PDF comes from the browser's Print, so no PDF library.

**How do you demo it reliably?** [DONE]
"Reset demo data" wipes and reloads the demo workspace and analyses the three cases, so they always start with the same known flags. It only works on a workspace marked as demo, and it keeps the audit log (append-only) with one extra "demo.reset" entry.

**How did you prepare it for the internet?** [DONE locally, not deployed yet]
Sign-in with a shared access code: the server returns a token signed with HMAC-SHA256 that expires after 8 hours, and every route except health checks it (tests show a forged, expired or missing token gets 401). The app refuses to start outside development without an access code, a long secret, rate limits and a real CORS origin, so a misconfigured deploy fails instead of running open. Rate limits per address (IPv6 per /64 block): 10 sign-ins, 20 heavy actions, 300 other requests per minute, answered with 429 and Retry-After; the production code must be 16+ random characters, and each wrong code logs a warning. I tried a shared lockout across all visitors and removed it: it let anyone lock everybody out, and with a ~95-bit code it added almost nothing. Every request writes one JSON log line with a request id, the route with ids hidden, status and duration; a crash returns only the request id, never the stack. Uploaded PDFs are parsed in a separate process that is killed after 20 seconds and, on Linux, capped in memory; on my laptop an upload through it took about 0.8 s. Limits: rate-limit counts live in one process's memory, and everyone shares one identity in the audit log.

**How does a deploy start the app safely?** [DONE locally, not deployed yet]
One script, `backend/scripts/start.sh`, used on any Linux host. It first runs `python -m app.cli prestart`: refuse unsafe production settings before touching the database, run `alembic upgrade head`, then load the demo data, keeping anything already there so it is safe on every start. Then it starts uvicorn with `--proxy-headers` (so rate limits see the visitor, not the host's proxy) and `--no-access-log` (one log line per request from my own middleware). Tests in `tests/test_cli.py` check that bad settings stop it before any migration and that it migrates and then loads the demo. Host choice and the trade-offs of free tiers (sleeping servers, wiped disks) are in `docs/deploy.md`.
