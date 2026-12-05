# Interview prep

**Rule:** answers describe only what is implemented and measured. Until then, each answer is marked **[PLANNED]** and must be rewritten from real code and results. Never claim a feature, metric or deployment that does not exist.

Status on 2026-12-05: Stage 0 only. **Nothing is implemented yet.**

---

**Why did you choose this problem?** [PLANNED]
I read 11 real analyst postings. The most common junior tasks were keeping supplier/product data accurate, investigating inconsistencies and keeping audit-ready records. Origin certificates appeared in trade roles. I built a tool for that recurring work. (Source: `docs/01-research-roles.md`.)

**Why not just use a chatbot?** [PLANNED]
A chatbot gives an answer without showing where it came from. Compliance needs every conclusion traced to a page or row, and the core checks must be repeatable. So rules are deterministic code; the LLM only writes a summary from evidence I give it, and the app works without it.

**How do you distinguish declared origin from verified origin?** [PLANNED]
Different fields. Six country concepts are stored separately. A declared origin is a claim with who said it and where. Established origin only exists as a human reviewer decision with jurisdiction, framework and date. The system cannot set it.

**How do you preserve provenance?** [PLANNED]
Every value has a `source_record`: file hash, sheet and row, or document page and character span, plus extraction method and confidence. Flags store rule id and version and link to evidence.

**How do you handle conflicting documents?** [PLANNED]
Both claims are kept. A rule (R002) raises a flag that shows both sources. The analyst decides; the decision is stored separately with a note.

**How do you prevent LLM hallucinations?** [PLANNED]
Evidence passed with ids; output must be JSON matching a schema; every cited id must exist; unsupported statements must say "insufficient evidence"; one retry then a template fallback; prompt and model versions stored. Tests check this. *(Add measured unsupported-claim rate after Stage 7.)*

**What runs without an LLM?** [PLANNED]
Everything except the optional AI narrative and optional AI field extraction.

**How do you evaluate extraction and discrepancy detection?** [PLANNED]
Three synthetic golden cases with known fields and expected flags; tests assert exact matches. Stage 7 benchmark compares manual vs assisted. *(Numbers go here only after measuring. Synthetic results do not prove real-world accuracy.)*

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
