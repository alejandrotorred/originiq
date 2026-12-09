# Demo data — fictional

Every company, address, VAT/DUNS number and product here is **invented**.
GTINs use the GS1 prefix `20…` (restricted circulation), which is never assigned to real products.

Regenerate with:

```powershell
uv run --directory backend python ../data/generators/make_seed_files.py
uv run --directory backend python ../data/generators/make_demo_pdfs.py
```

## Files

| File | Kind | Rows | Expected result |
|---|---|---|---|
| `suppliers.csv` | suppliers | 13 data rows (+1 blank, skipped) | 10 valid, 3 invalid, 8 warnings |
| `products.xlsx` (sheet `Products`) | products | 24 data rows | 20 valid, 4 invalid, 2 warnings (after suppliers are imported) |

Import suppliers first, so products can link to them.

## Planted data-quality problems

**suppliers.csv**
- Header `" Legal Name "` has stray spaces (auto-mapping still finds it).
- Country names instead of ISO codes: `Ireland`, `Viet Nam`, `USA`, `the Netherlands`, `Netherlands` → converted, with a warning.
- Row 6: DUNS with 8 digits → warning.
- Row 11: empty HQ country and unknown role `Agent` → warnings.
- Row 12: completely blank → skipped.
- Row 13: supplier code `S-003` repeated (spelling variant of row 4) → **error**.
- Row 14: legal name missing → **error**.
- Row 15: country `XX` → **error**.

**products.xlsx**
- A one-cell title line and an empty line above the real header (header is on row 3).
- Row 5: EAN with a wrong check digit → warning.
- Row 22: HS code `TBD` → **error**.
- Row 23: vendor `S-099` does not exist → warning; product imported without a supplier link.
- Row 24: product name missing → **error**.
- Row 25: SKU `prd-1001` duplicates `PRD-1001` (case differs) → **error**.
- Row 26: relationship `supplies` is not allowed → **error**.
- Column `Country of origin` (what the made-up ERP recorded) is mostly empty. Row 8 (PRD-2002) says **IE**: the ERP copied the Irish trader's HQ country into the origin field, although the goods are made in Viet Nam → rule **R003** in Case 2.
- Sheet `Notes` is ignored (only the first sheet is read unless another is chosen).

## Golden-case suppliers

- `S-001` Quorvane Components GmbH (DE) — clean case.
- `S-002` Tessaline Trading Ltd (IE trader, ships from NL) + `S-003` Velmora Precision (VN) — trader confusion.
- `S-004` Tecvoro Electronics (Jinhua) (CN) — conflicting paperwork.

## Documents (`documents/`, Stage 3)

Eight synthetic PDFs, one fact per `Label: value` line. `expected_fields.json` lists every field the extractor must find (page, raw text, normalised value, confidence); a test compares against it.

| Case | File | Type | What to notice |
|---|---|---|---|
| 1 clean | `case1_invoice.pdf` | invoice | origin DE, ships from Kassel DE |
| 1 clean | `case1_declaration.pdf` | declaration | manufacturer Quorvane, valid to 2027-06-30; lists three products: QC-BL60-24 (the case product) DE, QC-FN12-05 CN, QC-HX220-48 CZ. Only the case product's line counts (D-052) |
| 2 trader | `case2_invoice.pdf` | invoice | seller Tessaline (IE), ships from Rotterdam NL, **no origin printed** |
| 2 trader | `case2_certificate.pdf` | certificate | manufacturer **Velmora** (VN), origin VN |
| 2 trader | `case2_declaration.pdf` | declaration | manufacturer named as **Tessaline**; valid 2024-05-10 to 2025-05-09, so it **does not cover** the invoice of 2026-11-02; slash dates are **ambiguous** (confidence 0.70) |
| 3 conflict | `case3_invoice.pdf` | invoice | origin **Germany** |
| 3 conflict | `case3_declaration.pdf` | declaration | origin **"P.R. China"** (not understood, 0.40 → reviewer corrects to CN); part **TV-PS4810-B** ≠ TV-PS4810 |
| 3 conflict | `case3_bom.pdf` | BOM, 2 pages | lines 3 and 5 have **no origin**, line 6 has **no quantity** |

`uv run python -m app.cli load-demo` (from `backend/`) uploads these PDFs and attaches them to three cases: Case 1 → S-001 / PRD-1001, Case 2 → S-002 / PRD-2002, Case 3 → S-004 / PRD-3001. Analysing a case (Stage 4) matches names and part numbers and lists every origin statement with its source. Expected flags after **Analyse case** (golden test `backend/tests/test_flags_api.py`):

| Case | Flags | Why |
|---|---|---|
| 1 | none | everything agrees; a manufacturing site in DE supports the recorded origin |
| 2 | R003, R004, R006, R008, R009 | ERP origin IE = HQ country; two manufacturer names; declaration does not cover the invoice date (R006 v2, D-051); ships from NL, declared VN, no manufacturing site; ambiguous slash dates not yet checked |
| 3 | R005, R007, R008, R009 before review; **R002, R005, R007** after correcting "P.R. China" to China | part TV-PS4810-B; BOM gaps; the unreadable origin hides the DE/CN conflict until a person corrects it |
