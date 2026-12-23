"""Build practice cases 2-4 in data/practice/ (the owner plays the analyst).

Each case is a situation an origin analyst meets at work:

- 02-valves (easy): a German manufacturer's yearly supplier declaration ran out on
  31 Dec 2025 while shipments kept coming. Teaches validity periods, chasing the
  supplier, and a decided flag that reopens when a new shipment arrives.
- 03-sensor (medium): production moved from China to Viet Nam; the ERP still says CN.
  The bill of materials shows most parts come from China. Teaches R010, an incomplete
  BOM, a manufacturing subsidiary, and when NOT to change master data.
- 04-gearbox (hard): a UK trader sells a gearbox from an Italian group that is made in
  its Romanian plant. The parent declares Italy, the chamber certificate says Romania,
  the ERP says GB, the invoice makes a preferential EU claim and prints an ambiguous date.

Each case folder holds the ERP exports (suppliers .csv, products .xlsx), documents/
(what the analyst has on day one) and arrive-later/ (what the supplier sends after
being asked). Guides: docs/practice/guia-0N-*.md; answer keys: docs/practice/soluciones-0N-*.md;
test that keeps them true: backend/tests/test_practice_cases.py.

Every company, address and identifier is invented. GTINs use the GS1 prefix 20-29
(restricted circulation). Codes (P-2xx..P-4xx, PX-6xxx..PX-8xxx) do not clash with the
demo data or practice case 1, so all cases run inside the demo workspace.

Run from the repo root:
    uv run --directory backend python ../data/generators/make_practice_cases.py
"""

import csv
from pathlib import Path

from make_demo_pdfs import draw_document  # same folder; the script's folder is on sys.path
from make_seed_files import PRODUCT_HEADER, SUPPLIER_HEADER, gtin13
from openpyxl import Workbook

PRACTICE_DIR = Path(__file__).resolve().parents[1] / "practice"

Docs = dict[str, tuple[str, list[list[str]]]]

# ===================================================================== case 2: valves

VALVES_SUPPLIERS = [
    ["P-201", "Brandt Pneumatik GmbH", "DE", "Manufacturer", "DE287654321", "314159265",
     "Brandt Pneumatik; BRANDT PNEUMATIK GMBH", "Industriestrasse 44", "Stuttgart", "DE"],
    # "OEM" is how many ERPs write it, but it is not a role the import knows -> warning.
    ["P-202", "Pomorze Uszczelki Sp. z o.o.", "PL", "OEM", "PL5842716390", "",
     "", "ul. Przemyslowa 9", "Gdansk", "PL"],
    ["P-203", "Nordhavn Filtration A/S", "DK", "Manufacturer", "DK31852746", "287461935",
     "", "Industrivej 21", "Aarhus", "DK"],
]  # fmt: skip

VALVES_PRODUCTS = [
    # sku, name, description, mpn, gtin (filled below), hs, supplier, relation, recorded origin
    ["PX-6001", "Solenoid valve 5/2 G1/4 24 VDC", "Single solenoid, spring return",
     "BP-SV52-14-24", "", "8481.80", "P-201", "manufactures", "DE"],
    ["PX-6002", "Valve coil 24 VDC 4.8 W", "For BP-SV52 series", "BP-CL24-48", "",
     "8505.90", "P-201", "manufactures", "DE"],
    ["PX-6003", "Silencer G1/4 sintered bronze", "", "BP-SL14", "", "8481.90",
     "P-201", "manufactures", ""],
    # GTIN with a wrong check digit (typed by hand) -> warning.
    ["PX-6004", "Gasket set valve body NBR", "12 pieces", "PU-GS52", "BAD", "4016.93",
     "P-202", "manufactures", "PL"],
]  # fmt: skip

VALVES_DECLARATION_LINES = [
    "Supplier: Brandt Pneumatik GmbH",
    "Supplier address: Industriestrasse 44, 70565 Stuttgart, Germany",
    "Manufacturer: Brandt Pneumatik GmbH",
    "Manufacturing site: Esslingen am Neckar, Germany",
    "Customer: Demo Buyer Industrial Ltd",
    "",
    "Part number: BP-SV52-14-24",
    "Description: Solenoid valve 5/2 G1/4 24 VDC",
    "Origin type: Non-preferential",
    "Country of origin: Germany",
]

VALVES_DOCS: Docs = {
    "valves_declaration_2025.pdf": (
        "LONG-TERM SUPPLIER'S DECLARATION OF ORIGIN",
        [
            [
                "Declaration number: BP-LTD-2025-0042",
                "Date of issue: 2024-12-09",
                *VALVES_DECLARATION_LINES,
                # The yearly period. Shipments after 31 Dec are not covered -> R006.
                "Valid from: 2025-01-01",
                "Valid until: 2025-12-31",
                "",
                "~This declaration covers every shipment of the goods above between the",
                "~two dates. We will inform you at once if the origin changes.",
            ]
        ],
    ),
    "valves_invoice_2025-11.pdf": (
        "COMMERCIAL INVOICE",
        [
            [
                "Invoice number: BP-RE-2025-11873",
                "Invoice date: 2025-11-18",
                "Seller: Brandt Pneumatik GmbH",
                "Seller address: Industriestrasse 44, 70565 Stuttgart, Germany",
                "Buyer: Demo Buyer Industrial Ltd",
                "Ship from: Stuttgart, Germany",
                "",
                "Part number: BP-SV52-14-24",
                "Description: Solenoid valve 5/2 G1/4 24 VDC",
                "Quantity: 200 pcs",
                "Country of origin: Germany",
            ]
        ],
    ),
    "valves_invoice_2026-01.pdf": (
        "COMMERCIAL INVOICE",
        [
            [
                "Invoice number: BP-RE-2026-00291",
                # After the declaration ended: no declaration covers this shipment.
                "Invoice date: 2026-01-22",
                "Seller: Brandt Pneumatik GmbH",
                "Seller address: Industriestrasse 44, 70565 Stuttgart, Germany",
                "Buyer: Demo Buyer Industrial Ltd",
                "Ship from: Stuttgart, Germany",
                "",
                "Part number: BP-SV52-14-24",
                "Description: Solenoid valve 5/2 G1/4 24 VDC",
                "Quantity: 120 pcs",
                "Country of origin: Germany",
            ]
        ],
    ),
}

VALVES_LATER: Docs = {
    # A new shipment arrives while the analyst waits: the decided flag reopens.
    "valves_invoice_2026-03.pdf": (
        "COMMERCIAL INVOICE",
        [
            [
                "Invoice number: BP-RE-2026-00874",
                "Invoice date: 2026-03-10",
                "Seller: Brandt Pneumatik GmbH",
                "Seller address: Industriestrasse 44, 70565 Stuttgart, Germany",
                "Buyer: Demo Buyer Industrial Ltd",
                "Ship from: Stuttgart, Germany",
                "",
                "Part number: BP-SV52-14-24",
                "Description: Solenoid valve 5/2 G1/4 24 VDC",
                "Quantity: 300 pcs",
                "Country of origin: Germany",
            ]
        ],
    ),
    # The supplier's answer: the 2026 declaration, dates in German style.
    "valves_declaration_2026.pdf": (
        "LONG-TERM SUPPLIER'S DECLARATION OF ORIGIN",
        [
            [
                "Declaration number: BP-LTD-2026-0042",
                "Date of issue: 05.01.2026",
                *VALVES_DECLARATION_LINES,
                "Valid from: 01.01.2026",
                "Valid until: 31.12.2026",
                "",
                "~This declaration covers every shipment of the goods above between the",
                "~two dates. We will inform you at once if the origin changes.",
            ]
        ],
    ),
}

# ===================================================================== case 3: sensor

SENSOR_SUPPLIERS = [
    # Country written as a name -> warning. The ERP still has the old ship-from (CN).
    ["P-301", "Kestrel Sensortech Co., Ltd.", "Taiwan", "Manufacturer", "", "658123947",
     "Kestrel Sensortech; KESTREL", "No. 18 Keji 2nd Road", "Taichung", "CN"],
    ["P-302", "Brightwire Cable Co., Ltd.", "CN", "Manufacturer", "", "731940562",
     "Brightwire", "88 Huangpu Road", "Dongguan", "CN"],
    # No HQ country -> warning (imported, but the HQ is unknown).
    ["P-303", "Marlow Connectors Ltd", "", "Manufacturer", "GB284716593", "",
     "", "", "", ""],
    # No supplier code -> error.
    ["", "Taichung Precision Molding Co., Ltd.", "TW", "Manufacturer", "", "",
     "", "No. 5 Gongye Road", "Taichung", "TW"],
]  # fmt: skip

SENSOR_PRODUCTS = [
    # PLANTED: "China" written as a name (warning); the goods are now made in Viet Nam.
    ["PX-7001", "Inductive proximity sensor M18 PNP NO 8 mm", "Flush, M12 connector",
     "KS-IM18-PN8", "", "8536.50", "P-301", "manufactures", "China"],
    # Same supplier, different product: nobody has said it moved. Leave it alone.
    ["PX-7002", "Inductive proximity sensor M12 PNP NO 4 mm", "Flush, M12 connector",
     "KS-IM12-PN4", "", "8536.50", "P-301", "manufactures", "CN"],
    ["PX-7003", "Sensor cable M12 5 m PUR", "4-pole, straight", "BW-C12-5", "",
     "8544.42", "P-302", "manufactures", "CN"],
    ["PX-7004", "Mounting bracket M18 stainless", "", "KS-MB18", "", "7326.90",
     "P-301", "sells", "TW"],
    # Product name missing -> error.
    ["PX-7005", "", "Reflector for photoelectric sensor", "KS-RF50", "", "3926.90",
     "P-301", "sells", ""],
]  # fmt: skip

SENSOR_BOM_TOP = [
    "Product part number: KS-IM18-PN8",
    "Description: Inductive proximity sensor M18 PNP NO 8 mm",
    "Manufacturer: Kestrel Sensortech (Vietnam) Co., Ltd.",
    "",
]

SENSOR_DOCS: Docs = {
    "sensor_invoice.pdf": (
        "COMMERCIAL INVOICE",
        [
            [
                "Invoice number: KS-INV-2026-10-0457",
                "Invoice date: 2026-10-14",
                "Seller: Kestrel Sensortech Co., Ltd.",
                "Seller address: No. 18 Keji 2nd Road, Taichung, Taiwan",
                "Buyer: Demo Buyer Industrial Ltd",
                "Ship from: Hai Phong, Viet Nam",
                "",
                "Part number: KS-IM18-PN8",
                "Description: Inductive proximity sensor M18 PNP NO 8 mm",
                "Quantity: 500 pcs",
                "Country of origin: Viet Nam",
            ]
        ],
    ),
    "sensor_declaration.pdf": (
        "SUPPLIER'S DECLARATION OF ORIGIN",
        [
            [
                "Declaration number: KS-DO-2026-031",
                "Date of issue: 2026-05-04",
                "Supplier: Kestrel Sensortech Co., Ltd.",
                # The Vietnamese subsidiary, not the Taiwanese company in the ERP -> R004.
                "Manufacturer: Kestrel Sensortech (Vietnam) Co., Ltd.",
                "Manufacturing site: Bac Ninh, Viet Nam",
                "",
                "Part number: KS-IM18-PN8",
                "Origin type: Non-preferential",
                "Country of origin: Viet Nam",
                "Valid from: 2026-05-01",
                "Valid until: 2027-04-30",
                "",
                "~Production of this item moved from our Shenzhen plant to Bac Ninh",
                "~in April 2026.",
            ]
        ],
    ),
    "sensor_bom_r3.pdf": (
        "BILL OF MATERIALS",
        [
            [
                "BOM number: KS-BOM-IM18-PN8-R3",
                "Date of issue: 2026-05-04",
                *SENSOR_BOM_TOP,
                "Line 1 | Sensing coil and ferrite core | Part KS-CO18 | Qty 1 | Origin CN",
                "Line 2 | Sensor ASIC | Part KS-AS01 | Qty 1 | Origin CN",
                "Line 3 | PCB, bare board | Part KS-PB18 | Qty 1 | Origin CN",
                "Line 4 | Passive components set | Part KS-PC18 | Qty 1 | Origin CN",
                "Line 5 | Brass housing M18, nickel plated | Part KS-HS18 | Qty 1 | Origin VN",
                # No origin for the resin -> R007.
                "Line 6 | Potting resin | Part KS-PR01 | Qty 12 g | Origin -",
                "Line 7 | M12 connector insert | Part KS-CN12 | Qty 1 | Origin TW",
            ]
        ],
    ),
}

SENSOR_LATER: Docs = {
    "sensor_bom_r4.pdf": (
        "BILL OF MATERIALS",
        [
            [
                "BOM number: KS-BOM-IM18-PN8-R4",
                "Date of issue: 2026-11-26",
                *SENSOR_BOM_TOP,
                "Line 1 | Sensing coil and ferrite core | Part KS-CO18 | Qty 1 | Origin CN",
                "Line 2 | Sensor ASIC | Part KS-AS01 | Qty 1 | Origin CN",
                "Line 3 | PCB, bare board | Part KS-PB18 | Qty 1 | Origin CN",
                "Line 4 | Passive components set | Part KS-PC18 | Qty 1 | Origin CN",
                "Line 5 | Brass housing M18, nickel plated | Part KS-HS18 | Qty 1 | Origin VN",
                "Line 6 | Potting resin | Part KS-PR01 | Qty 12 g | Origin DE",
                "Line 7 | M12 connector insert | Part KS-CN12 | Qty 1 | Origin TW",
                "",
                "~Revision 4 replaces revision 3: origin of the potting resin added.",
            ]
        ],
    ),
    # Not a type OriginIQ knows (it is kept as "other"), but it is what an expert reads.
    "sensor_process_statement.pdf": (
        "MANUFACTURING PROCESS STATEMENT",
        [
            [
                "Document number: KS-MPS-2026-007",
                "Date of issue: 2026-11-26",
                "Supplier: Kestrel Sensortech Co., Ltd.",
                "Manufacturer: Kestrel Sensortech (Vietnam) Co., Ltd.",
                "Manufacturing site: Bac Ninh, Viet Nam",
                "Part number: KS-IM18-PN8",
                "",
                "Steps carried out in Bac Ninh, Viet Nam:",
                "1. SMT placement and reflow soldering of the ASIC and passives on the PCB",
                "2. Assembly of coil, populated PCB and connector into the housing",
                "3. Potting and curing",
                "4. Calibration of the switching distance (8 mm) on every unit",
                "5. 100% functional test, laser marking, packing",
                "",
                "Value added in Viet Nam: 41% of the ex-works price",
                "Components bought outside Viet Nam: 52% of the ex-works price",
                "",
                "~We confirm the above to the best of our knowledge. Demo document.",
            ]
        ],
    ),
}

# ===================================================================== case 4: gearbox

GEARBOX_SUPPLIERS = [
    # "UK" -> converted to GB (warning). The trader in the case.
    ["P-401", "Harwick Trading Ltd", "UK", "Trading company", "GB318274651", "402918736",
     "Harwick Trading; HARWICK", "Unit 7, Orwell Park", "Ipswich", "GB"],
    ["P-402", "Officine Meccaniche Orsolini S.p.A.", "IT", "Manufacturer", "IT03817240379",
     "529163847", "Orsolini; OMO", "Via del Lavoro 31", "Bologna", "IT"],
    ["P-403", "Kessler Schmierstoffe GmbH", "DE", "Manufacturer", "DE198273645", "",
     "Kessler Lubricants", "Hafenstrasse 3", "Mannheim", "DE"],
    # "England" is not a country code or a country name the import knows -> error.
    ["P-404", "Vale Bearings Ltd", "England", "Distributor", "", "", "",
     "12 Canal Street", "Sheffield", "GB"],
]  # fmt: skip

GEARBOX_PRODUCTS = [
    # PLANTED: GB, the trader's country. The papers say IT or RO, never GB.
    ["PX-8001", "Helical gear reducer RH90 i=20", "Foot mounted, B5 input flange",
     "OMO-RH90-20", "", "8483.40", "P-401", "sells", "GB"],
    # Same trader, same mistake probably, but no papers for it in this case.
    ["PX-8002", "Electric motor 1.5 kW IE3 B5", "4 pole, 400 V", "OMO-M90-15", "",
     "8501.52", "P-401", "sells", "GB"],
    ["PX-8003", "Gear oil ISO VG 220, 20 l", "Synthetic", "KL-GO220-20", "", "2710.19",
     "P-403", "manufactures", "DE"],
    # P-404 failed in the supplier import -> unknown supplier (warning).
    ["PX-8004", "Coupling half 28 mm", "Jaw type", "VB-CH28", "", "8483.60",
     "P-404", "sells", "GB"],
    # "EU" is not a country of origin in your records -> error.
    ["PX-8005", "Flange adapter B5 160", "", "OMO-FA160", "", "8483.90",
     "P-401", "sells", "EU"],
]  # fmt: skip

GEARBOX_DOCS: Docs = {
    "gearbox_invoice.pdf": (
        "COMMERCIAL INVOICE",
        [
            [
                "Invoice number: HTL-INV-26-1187",
                "Invoice date: 6 October 2026",
                "Seller: Harwick Trading Ltd",
                "Seller address: Unit 7, Orwell Park, Ipswich, United Kingdom",
                "Buyer: Demo Buyer Industrial Ltd",
                "Ship from: Felixstowe, United Kingdom",
                "",
                "Part number: OMO-RH90-20",
                "Description: Helical gear reducer RH90 i=20",
                "Quantity: 24 pcs",
                "Manufacturer: Officine Meccaniche Orsolini S.p.A.",
                "",
                # A preferential statement: another question than "where is it made".
                "Origin type: Preferential",
                "Agreement: EU-UK Trade and Cooperation Agreement",
                "Preferential origin: EU",
                "~Statement on origin: the exporter of the products covered by this document",
                "~declares that these products are of EU preferential origin.",
            ]
        ],
    ),
    "gearbox_declaration.pdf": (
        "SUPPLIER'S DECLARATION OF ORIGIN",
        [
            [
                "Declaration number: OMO-DO-2026-0077",
                "Date of issue: 02.03.2026",
                "Supplier: Officine Meccaniche Orsolini S.p.A.",
                "Manufacturer: Officine Meccaniche Orsolini S.p.A.",
                # The plant is in Romania, but the parent declares Italy -> R002 with the cert.
                "Manufacturing site: Timisoara, Romania",
                "",
                "Part number: OMO-RH90-20",
                "Origin type: Non-preferential",
                "Country of origin: Italy",
                "Valid from: 01.03.2026",
                "Valid until: 28.02.2027",
            ]
        ],
    ),
    "gearbox_certificate.pdf": (
        "CERTIFICATE OF ORIGIN",
        [
            [
                "Certificate number: RO-TM-2026-004512",
                # 4 May or 5 April? Both parts are 12 or less -> ambiguous -> R009.
                "Date of issue: 04/05/2026",
                "Exporter: OMR Drives S.R.L.",
                # A company that is not in your supplier list; a second manufacturer -> R004.
                "Manufacturer: OMR Drives S.R.L.",
                "Manufacturer address: Calea Sagului 150, Timisoara, Romania",
                "",
                # The plant's own part number -> R005.
                "Part number: RH90-20",
                "Country of origin: Romania",
                "Issuing body: Demo Chamber of Commerce Timis",
            ]
        ],
    ),
}

GEARBOX_LATER: Docs = {
    "gearbox_declaration_r1.pdf": (
        "SUPPLIER'S DECLARATION OF ORIGIN",
        [
            [
                "Declaration number: OMO-DO-2026-0077-R1",
                "Date of issue: 2026-11-20",
                "Supplier: Officine Meccaniche Orsolini S.p.A.",
                "Manufacturer: OMR Drives S.R.L.",
                "Manufacturing site: Timisoara, Romania",
                "",
                "Part number: OMO-RH90-20",
                "Origin type: Non-preferential",
                "Country of origin: Romania",
                "Valid from: 01.03.2026",
                "Valid until: 28.02.2027",
                "",
                "~This declaration replaces OMO-DO-2026-0077, which stated Italy in error.",
                "~OMR Drives S.R.L. (Timisoara) is a company of the Orsolini group; it",
                "~machines and assembles the RH series. Its own reference for OMO-RH90-20",
                "~is RH90-20.",
            ]
        ],
    ),
}

CASES = {
    "02-valves": ("valves", VALVES_SUPPLIERS, VALVES_PRODUCTS, VALVES_DOCS, VALVES_LATER, 6),
    "03-sensor": ("sensor", SENSOR_SUPPLIERS, SENSOR_PRODUCTS, SENSOR_DOCS, SENSOR_LATER, 7),
    "04-gearbox": ("gearbox", GEARBOX_SUPPLIERS, GEARBOX_PRODUCTS, GEARBOX_DOCS, GEARBOX_LATER, 8),
}


def products(rows: list[list[str]], series: int) -> list[list[str]]:
    """Fill the GTIN column; "BAD" becomes a valid-looking GTIN with a wrong check digit."""
    out = [list(row) for row in rows]
    for i, row in enumerate(out, start=1):
        good = gtin13(f"2000000{series}{i:04d}"[:12])
        if row[4] == "BAD":
            good = good[:-1] + str((int(good[-1]) + 1) % 10)
        row[4] = good
    return out


def write_suppliers_csv(path: Path, rows: list[list[str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(SUPPLIER_HEADER)
        writer.writerows(rows)


def write_products_xlsx(path: Path, rows: list[list[str]], series: int) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Products"
    ws.append(["Demo data - fictional practice file. Exported from a made-up ERP."])
    ws.append([])
    ws.append(PRODUCT_HEADER)
    for row in products(rows, series):
        ws.append(row)
    wb.properties.creator = "OriginIQ practice generator"
    wb.save(path)


def main() -> None:
    for folder, (stem, suppliers, prods, docs, later, series) in CASES.items():
        root = PRACTICE_DIR / folder
        for sub, batch in (("documents", docs), ("arrive-later", later)):
            (root / sub).mkdir(parents=True, exist_ok=True)
            for name, (title, pages) in batch.items():
                draw_document(root / sub / name, title, pages)
        write_suppliers_csv(root / f"suppliers_{stem}.csv", suppliers)
        write_products_xlsx(root / f"products_{stem}.xlsx", prods, series)
        print(f"{folder}: 2 spreadsheets, {len(docs)} + {len(later)} PDFs")


if __name__ == "__main__":
    main()
