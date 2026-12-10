# Design system (Stage 8.5, step 3)

The "Ledger" direction (D-053) in code. Two files hold it:

- `frontend/app/globals.css` — all colours, type sizes, spacing and radii as CSS variables at the top (section 1, "Tokens"), then plain HTML elements, then shared parts, then screen layouts. Change a token and every screen follows.
- `frontend/components/ui.tsx` — small React parts that only add the right class names: `Badge`, `Card`, `PageHeader`, `EmptyState`, `Breadcrumbs`, and `SEVERITY_TONE` (flag severity → badge tone).

## Tokens

| Group | Variables | Notes |
|---|---|---|
| Surfaces and text | `--ink`, `--ink-2`, `--page`, `--surface`, `--surface-2`, `--line`, `--line-strong` | D-053 colours |
| Accent | `--accent`, `--accent-hover`, `--accent-soft`, `--focus` | one accent only |
| Tones | `--{high,medium,low,info,ok}-{fg,bg,line}` | a label always carries a word, never colour alone |
| Type | `--font-sans` (Inter), `--font-mono`, `--text-xs` … `--text-2xl` | Inter via `next/font`, downloaded at build time, no request to Google in the browser |
| Spacing | `--space-1` (4 px) … `--space-7` (48 px) | |
| Shape | `--radius-sm`, `--radius`, `--radius-pill`, `--shadow`, `--shadow-raised` | |

The old names (`--bg`, `--fg`, `--muted`, `--card`, `--border`, `--good`, `--warn`, `--bad`) still work and point to the new tokens. The old pill classes map to the tones: `pill-bad` = high, `pill-warn` = medium, `pill-idle` = low, `pill-info` = info, `pill-good` = OK.

## Shared parts (CSS classes)

Button (primary by default, `.secondary`, `.linklike`, `.small-btn`; `.button-link` makes a link look like a button), `.card`, `.pill` + tone, `.alert` / `.notice` / `.unconfirmed`, `.empty-state`, `.page-header`, `.grid` (tables), `.field` / inputs, `.tabs` (underline style), `.stats` / `.stat`, `.plain-list`. One focus ring (`:focus-visible`) for everything a keyboard reaches; transitions are turned off for people who ask for reduced motion.

## Rules for new screens

1. No raw colours or pixel sizes in screen CSS: use a token.
2. Status labels go through `Badge` with a word from `lib/copy.ts`.
3. A page starts with `PageHeader`; an empty list shows `EmptyState` with the next step.
4. Ask before adding an icon library (D-053 left icons open).

## Limits

- Screens keep their current layout; only the look changed. Layout changes are steps 4–6.
- `Card`, `PageHeader` and `EmptyState` exist but are not used on screens yet (step 6). `Badge` is used on Today, the case flags and the status card; `PageHeader` on Today; `Breadcrumbs` on case and document pages.
- Contrast was picked to pass 4.5:1 but is measured in step 7.
- Menu (step 5): three groups split by thin lines; below 900 px a "Menu" button opens them as a list with the group names shown.

## Case page (step 6)

- Header: breadcrumbs, title, supplier + product, last analysis, then **Analyse again**, **Open report**, **Download report**.
- **Next step** box: the backend's `next_step` for the case (same rule as Today, tested); its button goes to the right tab or runs the action.
- Tabs: Flags (open count) · Who says what · Summary · Names and fields (count to check) · Conclusion. The address keeps the tab (`#who`), arrow keys move between tabs, and a "Go to flag" link (`#flag-…`) opens the Flags tab and that flag. Inactive tabs are hidden, not removed, so the summary does not reload.
- Side column: documents in the case, then "Case at a glance" (the five dimensions). Differs from D-053 item 6, which put the summary in the side column: the summary is long and cites evidence, so it got its own tab.
- **Who says what** (`components/WhoSaysWhat.tsx`): rows = questions, columns = each document then "Your records"; a conflicting cell is red **and** says "≠ Conflict"; a Result column says Conflict / Agree / One source / No source.
