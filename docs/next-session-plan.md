# Plan for the next session

Written 2026-12-12; updated 2026-12-13 after commits `1f38e3e` (home page polish 3–5) and `35b458c` (case report v2, D-058), CI green. Read this together with `TASKS.md`. Nothing here is approved yet. Each item says who it depends on.

## 1. To-do list, most important first

| # | Task | Why it matters | Who | Size |
|---|---|---|---|---|
| 1 | **Deploy** (Stage 8 part 2) and put the public link in the README | A portfolio project without a link is mostly invisible. Everything else is worth more once people can open it. The test material is now hidden, so nothing blocks it except the accounts | **You**: create the Neon, Render and Vercel accounts (`docs/deploy.md` §0, no card). Then Claude | 1 day |
| 2 | **Report v2 follow-ups**: print the demo case 2 report to PDF and check it by eye (page breaks, repeating headers); terminology pass outside the report (case screen, `copy.ts`: "country of dispatch", "cross-reference table", "audit trail"); new screenshots `01-home.png` and `05-report.png` | Report v2 was only checked on screen; the printed PDF is what an analyst files | Claude | ½ day |
| 3 | **Suggested fixes in import notes** (your request after the practice) | Turns import errors into a "likely cause + question to send" | Claude, after you choose libraries (§4: RapidFuzz, Babel) | 1 day |
| 4 | **Browser tests** (Playwright + axe) in CI | Catches broken screens and accessibility regressions before a push; good interview point. The frontend has no test runner yet | **You**: approve the new tool (already in "Waiting for owner") | ½–1 day |
| 5 | **Bigger practice session** (you play the analyst again) | Real use finds the bugs tests miss. In the same session: record a conclusion, try a reopen, use a document where R010/R011 fire, and **read the new report** as the analyst would | **You** (your time); Claude prepares the case | 1 session |
| 6 | Review items #9–#12 ("Accept" wording, printed names, country names in other languages, HS code from the invoice) | #11 and #12 get much easier with §4's Babel and HS dataset | **You**: choose the order | small each |
| 7 | Smaller open items: large workbooks option, preferential column in the product import, accepting a document value into the corrected file, Stage 9.3/9.5, "Try it in 3 minutes" idea | Useful, not urgent | **You**: a yes/no on each | — |

Done since the first version of this plan: ~~home page polish 3–5~~ (`1f38e3e`), ~~case report v2~~ (`35b458c`, D-058).

Recommended next session: **1 (if your accounts exist) → 2**. If the accounts are not ready, do 2, then 3 or 4 (whichever tool you approve).

## 2. What only you can do

- **Accounts for the deploy** (Neon, Render, Vercel; no card). This is the main blocker.
- **Approve new tools** before any install (project rule): each library in §4 you want, and Playwright.
- **Hosted LLM: a provider or none** (D-008). My advice: keep "none" until after the deploy. The rules are the product; an LLM adds cost and risk and is not needed for the demo.
- **Manual baseline**: time the 3 benchmark cases by hand (`docs/benchmark/README.md`), ideally with someone who has not seen the answers. Without it, `interview-prep.md` cannot claim a time saving.
- **Decisions waiting in TASKS**: review items order (#9–#12), large workbooks (option 1 or 2), preferential import column, Stage 9 rest.
- **Your time** for the next practice session.

## 3. Tips

- **One task per session, finished and committed.** The sessions that went best ended with one commit, tests and a browser check.
- **Deploy before new features.** Every feature after this point is worth more with a link.
- **Learn one code path per session for interviews.** Last time: `demo_snapshot` in `backend/app/services/overview.py`. This time: `action_rows` in `backend/app/services/report.py`. It sorts open flags most serious first, fills "who to ask" from a fixed rule-to-party map plus the case's supplier, and adds missing evidence types as "recommended" or "needed", so nothing in the table comes from an AI. Try explaining it in 3 sentences.
- **Saving tokens:** start each session with "read `docs/next-session-plan.md` and `TASKS.md`" (CLAUDE.md already says so). Use `npx ccusage` (§4) to see which sessions cost the most. Keep connectors you don't use turned off.
- **Stop adding rules for now.** Eleven rules are enough for an MVP; clarity and the report matter more now.
- **Restart the backend after editing it** when checking in the browser: on 2026-12-13 the `--reload` server kept serving old code once.

## 4. GitHub scan: what could add real value

Checked 2026-12-12 with the GitHub API (stars, last update, licence). Verdicts: **Yes** = recommend for the next sessions; **Later** = useful once something else exists; **No** = not worth it here, with the reason.

### For the product (code)

| Repository | Stars · updated · licence | What it gives OriginIQ | Verdict |
|---|---|---|---|
| [rapidfuzz/RapidFuzz](https://github.com/rapidfuzz/RapidFuzz) | 4.2k · Dec 2026 · MIT | Fast fuzzy matching. Replaces `difflib` in `matching.py`; powers the import suggestions ("Portgal" → Portugal, `P-140` → `P-104`) | **Yes**, for task 4. Small, no cost |
| [python-babel/babel](https://github.com/python-babel/babel) | 1.5k · Nov 2026 · BSD-3 | Country names in every language (CLDR data): "Allemagne", "Alemania", "Deutschland" → DE. Solves review item #11 instead of a hand-made list | **Yes**, for #11 and task 4 |
| [datasets/harmonized-system](https://github.com/datasets/harmonized-system) | 204 · Jul 2026 · ODC-PDDL (public domain) | The official HS code list as a CSV. Lets the import and #12 check that an HS heading really exists | **Yes**: data only, no new library |
| [microsoft/playwright](https://github.com/microsoft/playwright) + [dequelabs/axe-core](https://github.com/dequelabs/axe-core) | 102k · Apache-2.0 / 8k · MPL-2.0 | Browser tests for AC1/AC3 and automatic accessibility checks in CI | **Yes**, if you approve (task 5). Chromium only, to save RAM |
| [openapi-ts/openapi-typescript](https://github.com/openapi-ts/openapi-typescript) | 8.5k · Nov 2026 · MIT | Generates the frontend's TypeScript types from the FastAPI schema, so `lib/api.ts` can't drift from the backend (today the types are written by hand) | **Yes**, small. Dev-only tool |
| [schemathesis/schemathesis](https://github.com/schemathesis/schemathesis) | 3.9k · Dec 2026 · MIT | Sends generated requests to every API route and reports crashes (500s) | **Later**: after the deploy, as a hardening step |
| [datasets/un-locode](https://github.com/datasets/un-locode) | 196 · Dec 2026 · ODC-PDDL | Trade locations ("Rotterdam" → NL). Helps read ship-from places | **Later**, if place names cause trouble |
| [ocrmypdf/OCRmyPDF](https://github.com/ocrmypdf/OCRmyPDF) | 35k · Dec 2026 · MPL-2.0 | Adds a text layer to scanned PDFs (today: "maybe a scan; OCR is not supported") | **Later**: needs Tesseract + Ghostscript installed, also on the host |
| [567-labs/instructor](https://github.com/567-labs/instructor) / [pydantic/pydantic-ai](https://github.com/pydantic/pydantic-ai) | 14k / 22k · MIT | Schema-checked LLM output | **Later**, only if D-008 picks a provider. Our own schema check already does this with less code |
| [promptfoo/promptfoo](https://github.com/promptfoo/promptfoo) | 28k · MIT | Tests and red-teams LLM prompts | **Later**, same condition |
| [opensupplyhub/open-supply-hub](https://github.com/opensupplyhub/open-supply-hub) | 24 · MIT | Code of the open facility database (real factory names and addresses) | **Later**: future Module E (supplier risk); its API needs an account |
| [docling-project/docling](https://github.com/docling-project/docling) / [datalab-to/marker](https://github.com/datalab-to/marker) | 72k / 41k | Layout-aware PDF reading (tables) | **No for now**: heavy ML models, too much for 5.8 GB RAM. Revisit only for table layouts (D-052 limits) |
| [Kozea/WeasyPrint](https://github.com/Kozea/WeasyPrint) | 9.8k · BSD-3 | HTML → PDF for the report | **No**: needs GTK on Windows. The browser's print with `@media print` (already in Report v2's plan) is free |
| [moj-analytical-services/splink](https://github.com/moj-analytical-services/splink) / [dedupeio/dedupe](https://github.com/dedupeio/dedupe) | 2.6k / 4.5k · MIT | Record linkage at scale | **No**: overkill for a few hundred suppliers; RapidFuzz covers it |
| [pymupdf/PyMuPDF](https://github.com/pymupdf/PyMuPDF) | 11k · **AGPL** | Fast PDF engine | **No**: the AGPL licence would affect the whole project |
| [dimastbk/python-calamine](https://github.com/dimastbk/python-calamine) | 526 · MIT | Faster Excel reading | **No**: speed is not a problem at the 5,000-row limit |

**Supply-chain-specific repositories:** searches for "rules of origin", "trade compliance", "country of origin", "supplier risk" and "HS code" found only small projects (under 25 stars, mostly hackathons or student work). That's an honest finding and a good interview line: there is no strong open-source tool for this analyst work, and that is the gap OriginIQ sits in. The real value from GitHub here is the **open datasets** (HS codes, UN/LOCODE) and the general tools above.

### For how we work (Claude Code, tokens, connections)

| Repository | Stars · licence | What it gives | Verdict |
|---|---|---|---|
| [ccusage/ccusage](https://github.com/ccusage/ccusage) | 20k · MIT | `npx ccusage` reads your local Claude Code logs and shows tokens per day and per session. No account | **Yes**: costs nothing; shows where your limit goes |
| [upstash/context7](https://github.com/upstash/context7) | 66k · MIT | MCP server with up-to-date library docs (Next.js 16, FastAPI) so Claude doesn't guess old APIs (e.g. the Next 16 cacheComponents rules) | **Yes, try it**: one MCP entry. Its free plan may ask for a key for heavy use |
| [crystaldba/postgres-mcp](https://github.com/crystaldba/postgres-mcp) | 3.5k · MIT | Read-only SQL access to the local database for Claude | **Maybe**: useful for practice sessions ("check each step in the database"). Restricted mode only, local database only |
| [oraios/serena](https://github.com/oraios/serena) | 32k | Semantic code search and edits over MCP; reads less code per question | **Later**: worth it when the repo grows; adds setup and a background process (RAM) |
| [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp) | 41k · Apache-2.0 | Browser control for Claude | **No**: the app's built-in browser already does this |
| [yamadashy/repomix](https://github.com/yamadashy/repomix) | 30k · MIT | Packs a whole repo into one file for an AI | **No**: the opposite of saving tokens for daily work |
| [anthropics/skills](https://github.com/anthropics/skills) | 207k | Official example skills (e.g. web app testing) | **Reference only**: read for ideas; install nothing |

**My top 5 to choose from:** RapidFuzz, Babel, the HS code dataset, Playwright + axe, ccusage. The first three make task 4 and review items #11/#12 stronger; Playwright protects everything; ccusage protects your token limit.

## 5. Criterio's view (product and clarity)

Criterio reviewed the direction, not the code:

1. **Public link first.** Nobody can judge OriginIQ in 5 seconds if they can't open it. Deploy beats any new feature.
2. **The visitor's path is home → demo case → report.** The home page shows the conflict and report v2 now leads with a snapshot and actions (done 2026-12-13). Next: check it as a printed PDF.
3. ~~**Hide the test material**~~ Done 2026-12-12 (archived locally; a deploy never had them).
4. **README:** one screenshot or GIF of the home page conflict and the "Open the demo case" path at the top. Today a reviewer has to read before seeing anything.
5. **No new rules or modules for now.** More rules make the product harder to understand, not better. Polish what exists.

Still open from the home page review: the "Try it in 3 minutes" idea and the new home screenshot (TASKS).

## 6. Decide at the start of the next session

- Deploy first (are the Neon, Render and Vercel accounts ready?), or the report follow-ups?
- Which repositories from §4 do we install? (Each needs your yes.)
- Do you want Playwright now (task 4)?
