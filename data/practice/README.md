# Practice case — fictional

**Demo data.** Every company, address, identifier and product here is invented. GTINs use the
GS1 prefix `20…` (restricted circulation).

A case for the owner to work through by hand, playing the analyst. Guide (Spanish):
[`docs/practice/guia-practica.md`](../../docs/practice/guia-practica.md). Answer key:
[`docs/practice/soluciones.md`](../../docs/practice/soluciones.md). Test that keeps both true:
`backend/tests/test_practice_case.py`.

Regenerate with:

```powershell
uv run --directory backend python ../data/generators/make_practice_files.py
```

Codes (`P-1xx`, `PX-5xxx`) do not clash with the demo data, so the practice runs inside the demo
workspace. "Reset demo data" removes it.

## Story

Altamira Fluid Systems (`P-101`, distributor, Porto PT) sells a hydraulic hose assembly
(`PX-5001`) made by Korsvik Hidrolik (`P-102`, Gebze TR). The made-up ERP recorded **PT** as the
origin: the distributor's country, not where the hose is made.

## Planted problems and expected results

| Step | What is planted | Expected |
|---|---|---|
| Suppliers import | country names (2), 7-digit DUNS, duplicate code, missing name, country typo | 4 valid, 3 errors, 3 warnings; corrected file re-imported → 2 new, 4 unchanged |
| Products import | HS code "pending", unknown supplier P-140, relation "provides"; PX-5001 origin PT | 4 valid, 2 errors, 1 warning |
| First analysis | ERP origin = supplier HQ; certificate uses the factory part number; "Republic of Türkiye" not understood (0.40) | R003, R005, R009 |
| Correct the origin field to Turkey | | R009 resolved |
| Re-import products with PX-5001 = TR (+ the two error rows fixed) | | 2 new, 1 changed, 3 unchanged; R003 resolved; only R005 left |
| Checklist on 2026-12-08 | declaration valid until 2027-01-29; no certificate for PX-5002 | due soon (52 days); missing |

---

# Practice cases 2–4 (added 2026-12-14)

Same rules: fictional, run inside the demo workspace, codes do not clash (P-2xx–P-4xx,
PX-6xxx–PX-8xxx). Each folder has the ERP exports, `documents/` (day one) and
`arrive-later/` (the supplier's answer; the guide says when to use it).

Regenerate with:

```powershell
uv run --directory backend python ../data/generators/make_practice_cases.py
```

Test that keeps the guides and answer keys true: `backend/tests/test_practice_cases.py`.

| Folder | Level | Real-life situation | Flags on first analysis | Guide / answer key |
|---|---|---|---|---|
| `02-valves` | easy | German manufacturer's yearly declaration ended 31 Dec 2025; shipments kept coming | R006 (then it reopens when a new invoice arrives) | `docs/practice/guia-02-valvulas.md` / `soluciones-02-valvulas.md` |
| `03-sensor` | medium | Production moved China → Viet Nam; ERP still says CN; BOM mostly Chinese parts | R004, R007, R010 | `docs/practice/guia-03-sensor.md` / `soluciones-03-sensor.md` |
| `04-gearbox` | hard | UK trader, Italian group, Romanian plant; preferential EU claim; ambiguous date | R002, R003, R004, R005, R009 | `docs/practice/guia-04-reductor.md` / `soluciones-04-reductor.md` |

New things each case practises (not in case 1): validity periods vs invoice dates and a
reopened decision (2); a BOM, a manufacturing subsidiary, detaching a superseded document,
not changing data without evidence, recording a conclusion (3); preferential vs
non-preferential origin, two official documents that disagree, an ambiguous date, an
unmatched company, a part-number match confirmed only once proven (4).
