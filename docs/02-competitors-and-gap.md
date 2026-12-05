# 02 — Competitor benchmark and the gap

**Status:** Stage 0 deliverable · **Accessed:** 2026-12-05

## Method and limits

- I read each vendor's **own** public page. Everything below is what the vendor *claims*, not what I verified works.
- No pricing is public for any of them (all "request a demo").
- Altana's site returned almost no text (JavaScript page) and SAP's site blocked automated access (403). For those two, I mark details as **not verified** and only use press/news coverage as context.

## Benchmark

| Product | What it claims (paraphrased) | Main customer | Origin certificates / declarations? | Evidence & provenance? | URL read |
|---|---|---|---|---|---|
| **Sayari** | Large graph of company ownership and trade relationships; maps supply chains to source; forced-labour, sanctions/export-control and third-party-risk screening; every flag traceable to a source document | Enterprise compliance/procurement/legal teams; government | Not stated | **Yes** (sourced, traceable findings) | [sayari.com](https://sayari.com/) |
| **Altana** | AI map of global supply chains ("Atlas"), value-chain management, product passports; news reports US CBP contracts for trade enforcement | Large shippers, logistics firms, government | Not verified | Not verified | [altana.ai](https://altana.ai/) (no body text); context: [Axios 2025-10-31](https://www.axios.com/2025/10/31/cbp-altana-ai-trade) |
| **Sourcemap** | Supplier portal for n-tier mapping; transaction-level traceability with supplier evidence; tariff work that maps metals "for origin determination"; EUDR and customs filings; AI document review listed in navigation | Large manufacturers (auto, electronics, mining, CPG) | Origin determination named as a use case; certificates not stated | **Yes** (chain of custody, audit-ready docs) | [sourcemap.com](https://sourcemap.com/) |
| **Everstream Analytics** | Supply-chain risk platform: network map ("digital twin"), 24/7 risk alerts, supplier risk scorecards, sub-tier visibility | Supply chain, procurement, logistics teams | Not stated (homepage) | Not stated | [everstream.ai](https://www.everstream.ai/) |
| **TrusTrace** | Traceability + compliance data platform; **AI extracts, prefills and cross-checks** supplier-submitted documents (certificates, audits, test reports); submission-ready evidence | Fashion, footwear, textile brands | Not stated (generic certificates only) | **Yes** | [trustrace.com/platform](https://trustrace.com/platform) |
| **Thomson Reuters ONESOURCE FTA Management** | FTA qualification from BOM data and rules of origin; **automates solicitation of supplier origin certificates**; audit-ready repository linked to ERP; claims rules for 550+ FTAs | Importers, exporters, manufacturers | **Yes — explicitly** | Yes (audit trail) | [tax.thomsonreuters.com](https://tax.thomsonreuters.com/en/products/onesource-free-trade-agreement-management) |
| **e2open Global Trade** (ex-Amber Road) | Global trade management suite: denied-party screening, import/export management, duty programmes, trade content, FTA savings calculator | Importers/exporters across industries | Not explicitly stated | Not stated | [e2open.com/global-trade](https://www.e2open.com/global-trade/) |
| **SAP Global Trade Services** | Enterprise trade compliance inside SAP | SAP customers | Not verified (site blocked) | Not verified | — |

## Honest reading of the market

1. **Origin-certificate management already exists.** ONESOURCE FTA Management explicitly solicits supplier origin certificates and stores them for audit. Enterprise GTM suites (SAP GTS, e2open) cover adjacent work. OriginIQ must **not** claim "nobody does this".
2. **Network intelligence** (Sayari, Altana) answers *who owns whom* and *who ships to whom* using huge proprietary datasets. A portfolio project cannot and should not compete with that.
3. **Document AI with cross-checks** exists too (TrusTrace, and Sourcemap's AI document review), but is aimed at sustainability/traceability in specific sectors.
4. All of these are **enterprise, sales-led, ERP-integrated** products. None publishes pricing. None is something a junior analyst can open, inspect or run locally.

## The gap OriginIQ targets

Not a market gap. A **demonstrable workflow slice** that the big products bundle inside large systems:

> *One analyst, one case, a messy pile of files about one supplier and product. Show, claim by claim, what each document says, which evidence supports or contradicts it, which of the six "country" concepts each value really is, and why each flag was raised — with every rule readable and every value traceable to a page.*

What makes this slice worth building as a portfolio piece:

| OriginIQ does | Why it matters |
|---|---|
| Separates **six country concepts** (HQ, operating address, ship-from, manufacturing, declared origin, legally established origin) as different fields | The most common confusion in origin work; easy to explain in an interview |
| Stores **claims separately from evidence**, and machine output separately from human decisions | Shows audit-grade data modelling |
| **Transparent, versioned rules** with tests; no opaque score | Explainability you can defend line by line |
| **Works with no LLM**; LLM is optional and must cite supplied evidence | Shows responsible AI design |
| Runs **locally and free**, with synthetic data, open source | Reviewers can actually run it |

## What OriginIQ intentionally does not replicate

- Global trade or ownership graphs; proprietary bills-of-lading data.
- FTA qualification engines and tariff content for hundreds of agreements.
- Supplier portals and automated certificate solicitation (deferred, Module F later).
- Continuous disruption monitoring (Everstream's space).
- Customs filing of any kind.
- Legal origin determination.

## Interview line

"I studied Sayari, Sourcemap, TrusTrace, Everstream and Thomson Reuters' FTA tool. Origin-certificate management already exists in enterprise suites. I didn't try to compete with them. I built the investigation layer an analyst needs in front of those systems: reconcile mixed documents, separate the different meanings of 'country', and explain every flag with its evidence."
