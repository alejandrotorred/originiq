# 07 — Daily use and small teams (Stage 9 proposal)

**Status:** approved 2026-12-07 · 9.1 and 9.2 built (D-043) · Excel round trip replaces 9.4 (owner, 2026-12-07) · 9.3 and 9.5 not started

## Why this stage

The Stage 0 research ([01](01-research-roles.md), [02](02-competitors-and-gap.md)) found two things:

1. Big companies already have tools for origin certificates (ONESOURCE FTA, SAP GTS, e2open). They are sold through sales teams, with no public price, and need an ERP.
2. Analysts work in Excel, email and PDFs ("almost all" of the 11 postings named Excel).

The owner wants OriginIQ to be useful to the people who **don't** have those systems: small companies and people in inventory, purchasing or supply jobs who handle supplier paperwork by hand. Today OriginIQ works one case at a time, like a demo. This stage makes it fit a normal working day.

## Who it is for

| Person | Their situation | What they need from us |
|---|---|---|
| Purchasing / inventory person at a small manufacturer or importer | No ERP, or a small one that exports Excel. Supplier documents arrive by email. One person does it all, part-time. | Know what is missing or expiring; check new documents quickly; show an auditor or customer a clean file |
| Small exporter whose customers ask "where is this made?" | Has to answer with proof, every year | A checklist per supplier and part, and a report to send |
| Analyst at a bigger company | Has the big system, but the mismatches land on them | The investigation view we already have (Stages 4–7) |

## What we checked (2026-12-07, quick web search)

Most sources are software vendors, so their claims lean towards "buy software". I found **no independent survey of small businesses** about supplier documents. Treat these as signals, not proof.

- Vendor and consultancy blogs list the same problems with spreadsheets: old versions of a document, the same data typed into several places, and invoices / certificates / declarations that don't match each other ([Trademo](https://trademo.com/blog/trade-compliance-program-vs-spreadsheets), [iCustoms](https://www.icustoms.ai/blogs/compliance-team-paperwork-automation/), [Transport Topics](https://www.ttnews.com/articles/tariff-red-tape-small-firm)).
- One counterpoint: what usually fails is the lack of a simple, steady process, not the spreadsheet itself ([Peacock Tariff Consulting](https://www.peacocktariffconsulting.com/international-trade-compliance-software-consulting-choosing-and-implementing-the-right-technology-for-your-import-program/)). **Design note: the tool should give a routine, not just storage.**
- A quality forum user tracks 200+ supplier certificates in Excel, with colours at 60 and 30 days before expiry ([Elsmar forum](https://elsmar.com/elsmarqualityforum/threads/iso-certs-from-suppliers-expiration-tracking-method.84186/post-681881)). That is the "tool" small teams build for themselves.
- Expiry trackers exist (ExpirySuite, Certificial, Evidash). They track dates, but they **don't read the document or compare it with your own data** ([roundup](https://ustechautomations.com/resources/blog/best-manufacturing-supplier-compliance-management-software-2027), [GetApp](https://www.getapp.com/all-software/a/expirysuite/)).
- A vendor survey of 530 supply-chain and inventory staff says 52% still use spreadsheets ([Cin7](https://www.cin7.com/2025-state-of-inventory-intelligence-report/)). Netstock's SMB survey puts supplier lead-time changes as the top planning pressure ([Netstock](https://www.netstock.com/research/supply-chain-planning-report/)).

**Where OriginIQ fits:** between "a date tracker" and "an enterprise trade system". It reads the document, compares it with your spreadsheet, tells you what is wrong and what is missing, and keeps the proof. It is free, open source and works with only Excel and PDFs.

## Proposed features (in build order)

| # | Feature | The daily problem | Human still decides |
|---|---|---|---|
| 9.1 | **Document checklist per supplier and part**, with expiry dates read from the PDF; "Due soon / Expired / Missing" on the Today page | "Which certificates expire this month? Who hasn't sent theirs?" | Which documents are required |
| 9.2 | **Chase list + email drafts** (EN and ES) for missing or expiring documents: the tool writes the text, the person copies it into their own email | Writing the same request again and again | Whether and when to send. **The app never sends email.** |
| 9.3 | **Batch check**: upload many PDFs at once; the app suggests which supplier and part each one belongs to and groups them into cases | 40 PDFs in an inbox, checked one by one | Confirms every grouping (same rule as name matches today) |
| 9.4 | ~~Excel export~~ → **Excel round trip** (see the change below): re-import with a change preview, and download the person's own file corrected | Fixing the same thing twice: in OriginIQ and again in their Excel | Confirms every change before it is saved |
| 9.5 | **Easy start for a small team**: an empty workspace, a template spreadsheet to fill in, plain-word labels and short help on each screen | No ERP, no consultant, no training | — |

Every feature: tests, EN + ES text in `frontend/lib/copy.ts` and the backend messages (D-039, D-041), audit log entries, "Demo data" label kept.

## What we intentionally do NOT build, and why

- **Stock levels, reorder points, demand forecasts.** Many cheap tools already do this (inventory apps for small businesses). It would be "one more of the same", which the owner explicitly does not want.
- **Sending email or a supplier portal.** Sending needs an email account, deliverability work and consent. Copy-paste drafts give most of the value with none of the risk.
- **Legal origin decisions, HS classification, FTA rules.** Unchanged: they need a qualified person.

## Sizes and order

| Part | Est. working days |
|---|---|
| 9.1 Checklist + expiry | 2–3 |
| 9.2 Chase list + drafts | 1–2 |
| 9.3 Batch check | 2–3 |
| 9.4 Excel export | 1 |
| 9.5 Easy start | 1–2 |
| **Total** | **7–11** |

Stage 8 part 2 (deploy) waits only on the owner creating the free accounts, so the two can run in parallel. Recommended: build 9.1 and 9.2 first; they are the smallest and give the clearest "this saves me time" moment in a demo.

## Change 2026-12-07: Excel round trip instead of a plain export (owner request)

The owner pointed out double work: the person imports their Excel, OriginIQ finds problems, and then they must fix the same things again by hand in their own file. Re-importing the fixed file was also refused ("already imported"). So 9.4 becomes an **Excel round trip**: the person's Excel stays the master copy, OriginIQ is the reviewer.

1. Import the same file again: OriginIQ shows what is new, what changed and what is no longer in the file; the person confirms; nothing is deleted.
2. Download the file back, corrected: same sheets and columns, changed cells coloured with a note ("before / why"), plus a "Changes" sheet. Always a new file; the original is never overwritten.

Decision and limits: D-044.

## Ideas for later (small teams), saved 2026-12-07

Not approved yet; listed so they are not lost. Each needs an owner OK before building.

| Idea | The daily problem | Notes |
|---|---|---|
| **Calendar reminders**: a calendar file (`.ics`) with every "valid until" date and a reminder before it | People forget expiry dates until a customer or auditor asks | Imports into Outlook or Google Calendar; no account, nothing sent. Could go with 9.5 |
| **"Answer the customer" pack**: one page per product with the origin evidence and open questions, ready to send | Small exporters are asked "where is this made?" every year | Must keep the caveat: the system does not decide legal origin |
| **Product view**: everything known about one part across cases, documents and the checklist, and what is missing | Today the view is per case, but people think per part | Reuses claims, flags and checklist data |
| **Supplier upload link**: the supplier uploads their own documents through a private link | Chasing by email and saving attachments by hand | Needs the hosted app, link expiry, file checks and abuse limits. After deploy |
| **Live Excel connection** (OneDrive / Google Sheets) | Downloading and replacing the file by hand | Needs accounts, permissions and care (a bug would write to the real file). Only if testers ask |

## How we will know it helps

- Re-run the manual vs assisted benchmark ([benchmark/README.md](benchmark/README.md)) with a new task: "Find every missing or expiring document across 10 suppliers."
- Ask 2–3 real people in purchasing or inventory jobs (friends, classmates, LinkedIn contacts) to try the hosted demo with synthetic data and say what they would actually use. Their answers go in this document. No real company data.

## Open questions for the owner

1. Approve Stage 9 with these five parts, or cut some?
2. Is it OK that the app only drafts emails and never sends them?
3. Do you know anyone in a purchasing or inventory job who could try it for 15 minutes?
