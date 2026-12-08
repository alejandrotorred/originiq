"""Build the practice case in data/practice/ (the owner plays the analyst).

The story: a Portuguese distributor (Altamira) sells a hydraulic hose assembly that a
Turkish factory (Korsvik) makes. The made-up ERP recorded Portugal as the origin
(the distributor's country). The paperwork says Turkey, but one document writes the
country in a way the reader does not understand, and the certificate uses the
factory's own part number. Step-by-step guide: docs/practice/guia-practica.md.
Answer key: docs/practice/soluciones.md.

Every company, address and identifier is invented. GTINs use the GS1 prefix 20-29
(restricted circulation). Codes (P-1xx, PX-5xxx) do not clash with the demo data,
so the practice can run inside the demo workspace; "Reset demo data" removes it.

Run from the repo root:
    uv run --directory backend python ../data/generators/make_practice_files.py
"""

import csv
from pathlib import Path

from make_demo_pdfs import draw_document  # same folder; the script's folder is on sys.path
from make_seed_files import PRODUCT_HEADER, SUPPLIER_HEADER, gtin13
from openpyxl import Workbook

PRACTICE_DIR = Path(__file__).resolve().parents[1] / "practice"

SUPPLIERS = [
    # The distributor in the case. Country written as a name -> warning, converted to PT.
    ["P-101", "Altamira Fluid Systems, Lda.", "Portugal", "Distributor", "PT 509 876 543",
     "412356789", "Altamira Fluid; ALTAMIRA FLUID SYSTEMS", "Rua do Freixo 210", "Porto", "PT"],
    # The factory that really makes the hose.
    ["P-102", "Korsvik Hidrolik Sanayi A.S.", "TR", "Manufacturer", "", "523467891",
     "Korsvik Hydraulics", "Gebze OSB 4. Cadde No 12", "Gebze", "TR"],
    # DUNS with 7 digits -> warning.
    ["P-103", "Brenhal Seals S.L.", "ES", "Manufacturer", "ESB87654321", "6345678",
     "", "Poligono Industrial Norte 5", "Valencia", "ES"],
    # Country written as a name -> warning, converted to CZ.
    ["P-104", "Vintermark Rubber s.r.o.", "Czechia", "Manufacturer", "CZ12345678", "",
     "", "Prumyslova 8", "Zlin", "CZ"],
    # Same code as row 2, another spelling of the same company -> error (duplicate).
    ["P-101", "Altamira Fluid Systems Lda", "PT", "Distributor", "", "",
     "", "", "", "PT"],
    # Legal name missing -> error.
    ["P-105", "", "IT", "Manufacturer", "", "", "", "Via Roma 3", "Brescia", "IT"],
    # Country typo -> error.
    ["P-106", "Lusoflex Mangueiras, S.A.", "Portgal", "Manufacturer", "", "",
     "", "Zona Industrial 14", "Braga", "PT"],
]  # fmt: skip

PRODUCTS = [
    # sku, name, description, mpn, gtin (filled below), hs, supplier, relation, recorded origin
    # PLANTED: the ERP recorded PT (the distributor's country). The goods are made in TR.
    ["PX-5001", 'Hydraulic hose assembly 1/2" x 800 mm', "2-wire braid, crimped JIC ends",
     "PX-HA12-800", "", "4009.42", "P-101", "sells", "PT"],
    ["PX-5002", 'Hydraulic fitting JIC 1/2"', "Straight, zinc plated", "PX-FJ12", "",
     "7307.22", "P-101", "sells", ""],
    ["PX-5003", "O-ring kit NBR", "382 pieces, 30 sizes", "BS-OR382", "", "4016.93",
     "P-103", "manufactures", ""],
    # HS code not filled in yet -> error.
    ["PX-5004", "Hose protection sleeve 20 mm", "Per 10 m", "VM-PS20", "", "pending",
     "P-104", "manufactures", ""],
    # Supplier P-140 does not exist -> warning, imported without a supplier link.
    ["PX-5005", "Rubber gasket DN50", "EPDM", "VM-GK50", "", "4016.93", "P-140", "sells", ""],
    # Relationship word not allowed -> error.
    ["PX-5006", "Hose clamp 25-40 mm", "Stainless steel", "BS-HC40", "", "7326.90",
     "P-103", "provides", ""],
]  # fmt: skip

FOOTNOTE = "~We declare that the goods described above originate in the country stated."

DOCUMENTS: dict[str, tuple[str, list[list[str]]]] = {
    "practice_invoice.pdf": (
        "COMMERCIAL INVOICE",
        [
            [
                "Invoice number: AFS-FT-2026-0931",
                "Invoice date: 2026-11-24",
                "Seller: Altamira Fluid Systems, Lda.",
                "Seller address: Rua do Freixo 210, 4300-219 Porto, Portugal",
                "Buyer: Demo Buyer Industrial Ltd",
                "Ship from: Porto, Portugal",
                "",
                "Part number: PX-HA12-800",
                'Description: Hydraulic hose assembly 1/2" x 800 mm',
                "Quantity: 150 pcs",
                "Country of origin: Turkey",
            ]
        ],
    ),
    "practice_declaration.pdf": (
        "SUPPLIER'S DECLARATION OF ORIGIN",
        [
            [
                "Declaration number: AFS-DEC-2026-118",
                "Date of issue: 2026-02-01",
                "Supplier: Altamira Fluid Systems, Lda.",
                "Manufacturer: Korsvik Hidrolik Sanayi A.S.",
                "Manufacturing site: Gebze, Kocaeli, Turkey",
                "",
                "Part number: PX-HA12-800",
                # Not in the country list on purpose: read with low confidence -> review.
                "Country of origin: Republic of Türkiye",
                "Valid from: 2026-02-01",
                # Ends soon after the practice date -> "due soon" on the checklist.
                "Valid until: 2027-01-29",
                "",
                FOOTNOTE,
            ]
        ],
    ),
    "practice_certificate.pdf": (
        "CERTIFICATE OF ORIGIN",
        [
            [
                "Certificate number: TR-CO-2026-208117",
                "Date of issue: 12 March 2026",
                "Exporter: Korsvik Hidrolik Sanayi A.S.",
                "Manufacturer: Korsvik Hidrolik Sanayi A.S.",
                "Manufacturer address: Gebze OSB, Kocaeli, Turkey",
                "",
                # The factory's own part number, not the distributor's -> R005.
                "Part number: KH-2SN-08-0800",
                "Country of origin: Turkey",
                "Issuing body: Demo Chamber of Commerce",
            ]
        ],
    ),
}


def products() -> list[list[str]]:
    rows = [list(row) for row in PRODUCTS]
    for i, row in enumerate(rows, start=1):
        row[4] = gtin13(f"20000005{i:04d}")
    return rows


def write_suppliers_csv(path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(SUPPLIER_HEADER)
        writer.writerows(SUPPLIERS)


def write_products_xlsx(path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Products"
    ws.append(["Demo data - fictional practice file. Exported from a made-up ERP."])
    ws.append([])
    ws.append(PRODUCT_HEADER)
    for row in products():
        ws.append(row)
    wb.properties.creator = "OriginIQ practice generator"
    wb.save(path)


def main() -> None:
    (PRACTICE_DIR / "documents").mkdir(parents=True, exist_ok=True)
    write_suppliers_csv(PRACTICE_DIR / "practice_suppliers.csv")
    write_products_xlsx(PRACTICE_DIR / "practice_products.xlsx")
    for name, (title, pages) in DOCUMENTS.items():
        draw_document(PRACTICE_DIR / "documents" / name, title, pages)
    print(f"Wrote 2 spreadsheets and {len(DOCUMENTS)} PDFs to {PRACTICE_DIR}")


if __name__ == "__main__":
    main()
