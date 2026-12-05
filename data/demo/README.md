# Demo data — fictional

Every company, address, VAT/DUNS number and product here is **invented**.
GTINs use the GS1 prefix `20…` (restricted circulation), which is never assigned to real products.

Regenerate with:

```powershell
uv run --directory backend python ../data/generators/make_seed_files.py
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
- Sheet `Notes` is ignored (only the first sheet is read unless another is chosen).

## Golden-case suppliers (used from Stage 3)

- `S-001` Quorvane Components GmbH (DE) — clean case.
- `S-002` Tessaline Trading Ltd (IE trader, ships from NL) + `S-003` Velmora Precision (VN) — trader confusion.
- `S-004` Tecvoro Electronics (Jinhua) (CN) — conflicting paperwork.
