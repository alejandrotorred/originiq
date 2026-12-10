# Stage 8.5 · Step 2 — Design direction

> **Owner's choice (2026-12-09): Direction A with B's "Who says what" grid** (not B's monospace codes). Recorded as D-053 in `DECISIONS.md`.

**Date:** 2026-12-09 · **Mock-ups:** design canvas "OriginIQ design direction" (private claude.ai artifact, owner only): https://claude.ai/artifact/6S86UXekNts8LgnH5BiYVm · **Built from:** the problems in [01-review.md](01-review.md). Nothing in the app has changed yet.

The canvas shows two directions, each with the same two screens and the same demo data: the **home page with Today** and the **Case 2 page**.

## What both directions fix

| Review problem | Both directions |
|---|---|
| No home page for a newcomer | A welcome block on top of Today: what OriginIQ is in one sentence, "Open the demo case", "How it works". It can be hidden once you know the app |
| No hierarchy | Counters, then the work list, then side panels. Grey intro paragraphs removed: one short line where needed. Severity is a coloured label *with a word* (High / Medium / Low / Info), never colour alone |
| Case page too long | A case header (title, supplier, product, status, main actions); flags first; "what the sources say" as one table instead of seven columns of cards; dashboard, summary, conclusion and documents in a side column |
| Weak navigation | Menu grouped as **Work** (Today, Checklist, Cases) · **Data** (Documents, Import data) · **Help** (How it works); breadcrumbs ("Cases / Case 2"); the report buttons live in the case header |
| Repeated sentences, long lists | "Next: check 19 fields and 5 name matches" instead of the same sentence on every row; documents to check grouped by case |
| No design system | One set of colours, one type scale, one radius and one spacing step per direction (below) |

## Direction A — "Ledger": calm and precise

- **Feel:** a careful audit tool. Lots of white, one blue accent, rounded cards, generous spacing.
- **Menu:** top bar with the three groups separated by thin lines; it wraps on a phone.
- **Type:** Inter (free, self-hosted with Next.js `next/font`, no extra install).
- **Colours:** ink `#16181D`, secondary text `#5B6270`, page `#F6F7F9`, cards `#FFFFFF`, lines `#E3E5EA`, accent `#2446A6`. Labels: high `#B42318` on `#FEF3F2`, medium `#93370D` on `#FFF4E5`, low `#475467` on `#F2F4F7`, OK `#067647` on `#ECFDF3`.
- **Case page:** section tabs (Overview · Flags · What the sources say · Documents · Conclusion), a blue "Next step" box, flags as a list with the high flag open, "What the sources say" as a question-by-question table (documents say / your records say / result).

## Direction B — "Workbench": dense and fast

- **Feel:** a tool for someone who works in it all day. Dark side menu, tables, smaller type, codes in a monospace font.
- **Menu:** dark side bar with the three groups and live counts (Today 6, Checklist 5); it stacks above the page on a phone.
- **Type:** IBM Plex Sans + IBM Plex Mono for codes (`CASE-2`, `S-002`, rule ids). Free, self-hosted the same way.
- **Colours:** ink `#151A18`, secondary `#5A615E`, side menu `#14211E`, accent teal `#0B6B58`, lines `#E1E4E2`. Severity in text colour; small bars show the flag mix per case.
- **Case page:** flags as a table with the high flag open, and a **"Who says what" matrix**: one column per source (certificate, declaration, invoice, your records), conflicting cells in red.

## My recommendation

**Direction A as the base, with two parts of B:** the "Who says what" matrix (one column per source is the clearest picture of a conflict I have tried) and monospace for codes and rule ids.

Why A: the two audiences are a compliance analyst on a first visit and a recruiter opening a public link. A is easier to understand in the first minute, works better on a phone (a top menu that wraps is simpler than a side bar), and keeps the calm, serious tone the review said to keep. B is better for heavy daily use; its density can come later as a "compact" setting if real users ask for it.

## What happens after you choose

1. A DECISIONS entry with the chosen direction and its colours and type.
2. Step 3: the design system in code (CSS variables and a few shared components: button, card, label, table, page header), with no new packages unless you agree. `next/font` is part of Next.js; icons would be `lucide-react` (a new dependency: your OK first) or a handful of inline SVGs.
3. Then home page, navigation and the screens one by one (steps 4–6), with the practice-session fixes.

## Limits of these mock-ups

- Static pictures: buttons and tabs do not work, and the numbers are the demo data of 2026-12-09.
- Only two screens per direction; Checklist, Documents, document review, Import and How it works follow the chosen direction in step 6.
- Spanish and phone layouts are not drawn; both directions are built to wrap, and step 7 checks them in the real app.
- Contrast was chosen to pass 4.5:1 for text but has not been measured in the browser yet (step 7).
