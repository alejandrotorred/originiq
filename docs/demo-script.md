# Five-minute demo script

For a reviewer or hiring manager. All data is fictional. Times are targets.

**Before you start:** backend and frontend running (README steps 3–4). On the home page click **Reset demo data** (or run `uv run python -m app.cli reset-demo` in `backend/`). This reloads the three cases and analyses them. Have `docs/screenshots/` open as a fallback.

| Time | Screen | Do | Say |
|---|---|---|---|
| 0:00 | Home | Point at the yellow banner and the status card. | "OriginIQ helps a trade-compliance analyst check where a product is really made. Everything is synthetic demo data, and it never decides origin: a person does." |
| 0:20 | `/cases` | Show the three cases and the open-flag counts. | "Three ready-made cases: one clean, one with a trader in the middle, one with conflicting paperwork." |
| 0:40 | Case 2 | Scroll the **Case dashboard**. | "Five separate views instead of one score, each showing what it is based on." |
| 1:10 | Case 2 → origin picture | Show head office IE, ship-from NL, manufacturing site "no statement", declared origin VN. | "The classic mistake is to take the seller's country as the origin. Here the seller is Irish, goods ship from Rotterdam, the certificate says Vietnam. Each value keeps its own source." |
| 1:40 | Case 2 → Flags | Open **R004**. Read "Fires when", the values used and the two evidence lines. Click **open** on one. | "Every flag stores the rule id and version, the values it used and the exact text it relied on." (The document page opens with the field highlighted.) |
| 2:20 | Back to Case 2 | Accept R004, or dismiss with a note. | "Decisions are stored separately and audited; the machine's output is never overwritten." |
| 2:40 | Case 3 → Fields to review | Open the declaration from "Fields to review first". Correct "P.R. China" to `China`. Go back, click **Analyse case**. | "The system could not read this value, so it asked instead of guessing. After the correction, the real conflict appears: invoice says Germany, declaration says China (R002). Two flags resolve." |
| 3:30 | Case 3 → Matches | Point at the near part number `TV-PS4810-B` ("document has extra 'B'"). | "Only exact identifiers are matched automatically. Near matches wait for a person." |
| 3:50 | Case 3 → Case summary | Click **Write summary**. Hover a citation. | "Every sentence cites evidence ids. Without an AI model a fixed template writes it. With a local model on, an answer is only shown if every citation, country and rule id checks out." |
| 4:20 | Case 3 → **Open report** | Scroll the report; press Ctrl+P to show Save as PDF. | "The report has the summary, facts, flags with evidence, every statement, the gaps still open, the sources, the rules and versions that ran, and the case history, with the reviewer caveat at top and bottom." |
| 4:45 | (talk) | | "272 automated backend tests, CI on GitHub. On the three synthetic cases the pipeline finds all 8 expected rule hits and reads all 58 expected fields; that only proves it does what it was built for on synthetic data. The manual-vs-assisted timing still needs a real reviewer." |

**If something goes wrong:** click **Reset demo data** and continue from the same step; or show the matching screenshot in `docs/screenshots/`.

**Likely questions:** see [interview-prep.md](interview-prep.md).
