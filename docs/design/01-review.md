# Stage 8.5 · Step 1 — Review of the current screens

**Date:** 2026-12-09 · **Reviewed:** every screen in the browser (Today, Checklist, Cases, a case page, Documents, document review, Import data, How it works), desktop 1280 px and phone 375 px, English and Spanish. Screenshots in [`review/`](review/). The printable report has its own plan ("Case report v2" in `TASKS.md`) and is not reviewed here.

## In short

The app works and its words are honest and careful, but it looks like a long admin form: every section is the same white box on a beige page, with a grey paragraph on top. Nothing tells the eye what matters first, and a first-time visitor lands in a work queue ("89 document fields to check") with no idea what OriginIQ is.

The five biggest problems, in order:

1. **No home page for a newcomer.** "Today" is a work list. What OriginIQ is and how it works sits at the very bottom ([02](review/02-today-bottom.jpg)).
2. **No visual hierarchy.** Every card has the same weight, the same border and the same grey intro text, so the important things (open high flags, the next step) look like the rest.
3. **The case page is far too long:** about 5,000 px on desktop and 8,200 px on a phone (6 and 10 screens). Seven sections are stacked with no way to jump between them.
4. **No design system.** One 320-line CSS file, about 20 one-off colours, the system font, no icons, and no shared buttons, cards, tables or labels. Each screen solves the same problem slightly differently.
5. **Weak links between sections.** The menu puts daily work, setup and help side by side as six equal links. A document page does not link back to its case. Tab titles do not name the case.

## Across all screens

| # | What | Where | Why it matters |
|---|---|---|---|
| G1 | Same white card for everything; grey intro paragraph on every card | all | No hierarchy: the eye cannot find what matters. The intros are good text, but they compete with the content |
| G2 | About 20 hard-coded colours; no spacing or type scale | `globals.css` | Hard to keep consistent, and the reason screens drift apart |
| G3 | Four kinds of coloured label that look alike: flag severity (High / Medium / Low), document status (Missing / Expires soon), dashboard verdict (Problem / Check) and counters | Today, Checklist, case | The same pill means different things on different screens |
| G4 | Coloured top border on stat boxes; plain blue buttons; native "Choose file" inputs | Today, Checklist, Documents, Import | Looks unfinished next to the rest |
| G5 | Developer details shown to users: `data/demo/documents/` paths, raw codes before names ("S-002 · …"), test cases called "(Claude test)" | Documents, Import, lists | Breaks the product feel (the test cases are demo data and go away with "Reset demo data") |
| G6 | Mixed date formats: "09/12/2026, 22:00" next to "2026-11-02" | case, documents | Hard to read; 09/12 is ambiguous for an English reader |
| G7 | Long names wrap onto 3–4 lines in tables | Cases list, checklist table | Tables look broken and are hard to scan |
| G8 | Flat menu of six links: daily work (Today, Checklist, Cases), setup (Documents, Import data) and help (How it works) look the same. Only "← Cases" as a way back | menu, all pages | People do not see the flow (import → documents → case → report) |
| G9 | Browser tab titles: the case page says "Investigation cases", and they stay English in Spanish | all | Many tabs open = cannot tell them apart |

## Screen by screen

**Today** ([01](review/01-today.jpg), [02](review/02-today-bottom.jpg))
- Works: four counters at the top, then one next step per case: the right idea.
- Fix: the same step sentence is repeated on every row ("Check fields and name matches — Confirm or correct…"); "Documents waiting for a check" is a long list of file names (two are both called `case1_declaration.pdf`) without their case; "How the work flows", "New here?" and the system status come last.

**Checklist** ([03](review/03-checklist.jpg), [04](review/04-checklist-table.jpg))
- Works: the status counters and the ready-made email per supplier.
- Fix (already in TASKS from the practice session): "Add a document you need" is at the very bottom. Also: the email cards take a lot of space; the table is dense; "Remove" is a plain link next to each row, easy to click by mistake.

**Cases list** ([05](review/05-cases.jpg))
- Fix: the heading "Investigation cases" appears twice (page and card); case titles wrap onto 3–4 lines; numbers are not aligned; the "create case" form sits under the table.

**Case page** ([06](review/06-case-top.jpg), [07](review/07-case-flags.jpg), [08](review/08-case-origin-picture.jpg))
- Works: flags fold open one by one, with severity, rule and review state on one line. That is the strongest part of the page.
- Fix: order and length. Dashboard → flags → summary → origin picture → conclusion → matches → documents, all stacked. The three report buttons sit at the top before anything is known (the owner looked for them after the summary). The five dashboard boxes are small grey text. The origin picture is dense: small text, long file links and red "contradicted by" lines everywhere, so a real conflict does not stand out. The conclusion form is long.
- Idea for step 2: a case header with the status and the main actions that stays visible, and the page split into a few parts you can jump to (for example Overview · Flags · Evidence · Documents · Report).

**Documents** ([09](review/09-documents.jpg))
- Fix: native file picker; a developer path in the help text; the list does not say which case a document belongs to.

**Document review** ([10](review/10-document-review.jpg))
- Works: the best screen. Fields on the left, the page text on the right with the field highlighted.
- Fix: three buttons on every row (Confirm / Correct / Reject) make a wall of buttons; confidence is a bare number (0.95); no link back to the case.

**Import data** ([11](review/11-import.jpg))
- Fix: a nearly empty page with a native file picker and a developer path; the steps (upload → mapping → check → save) are not shown before you start.

**How it works** ([12](review/12-guide.jpg))
- Works: clear, honest content (who, where the data comes from, a normal day, glossary).
- Fix: a wall of text with no picture; the four-step flow appears here and again on Today, written twice.

## Phone and Spanish

- **Good:** nothing is wider than the screen (fixed in 9.1–9.2), and the Spanish text fits the cards.
- **Menu:** two rows on a phone in English and three in Spanish ("Control de documentos" is long) ([13](review/13-phone-today.jpg), [15](review/15-phone-today-es.jpg)). It needs a compact menu on small screens.
- **Case page:** 10 screens of scrolling; the report buttons stack into big blocks ([14](review/14-phone-case.jpg)).
- **Spanish desktop** ([16](review/16-checklist-es.jpg)): fine; only the tab titles stay in English (G9).

## Keep

- The calm, serious tone (this is an audit tool, not a game) and the honest wording ("not a decision", "OriginIQ never sends anything").
- The "Demo data" banner, the disclaimer, the EN | ES switch.
- One next step per case on Today; flags that fold open; the two-column document review.

## Not checked yet

- Contrast and keyboard use were not measured; that is step 7 of this stage. At a glance the grey text and the pale labels look borderline.
- The sign-in screen (sign-in is off in development) and the printable report (own plan).

## Questions for step 2 (design direction)

These are the choices to make before building. I will bring options with mock-ups:

1. **Tone:** calm and precise (a professional audit tool, lots of white, one accent colour) or bolder (stronger colours, bigger type)? My recommendation: calm and precise, because the users are compliance analysts and recruiters judge it as a work tool.
2. **Home page:** a short welcome for new visitors (what it is, who it is for, "open the demo case") above the Today work list, or a separate welcome page?
3. **Navigation:** group the menu as *Work* (Today, Checklist, Cases) · *Data* (Documents, Import) · *Help*, as a top bar or a side bar?
4. **Case page:** tabs or one page with a sticky section menu?
5. **New packages (needs your OK, both free):** a self-hosted font through Next.js (`next/font`, no new install) and an icon set (`lucide-react`, a new dependency). Without them it stays on the system font and text labels.
