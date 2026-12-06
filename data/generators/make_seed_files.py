"""Build the synthetic demo spreadsheets in data/demo/.

All company names, addresses and identifiers are invented. GTINs use the GS1
prefix 20-29 ("restricted circulation"), which is never assigned to real products.

The files contain deliberate data-quality problems so the importer has something
to catch. The list of planted problems is in data/demo/README.md.

Run from the repo root:
    uv run --directory backend python ../data/generators/make_seed_files.py
"""

import csv
from pathlib import Path

from openpyxl import Workbook

DEMO_DIR = Path(__file__).resolve().parents[1] / "demo"


def gtin13(body12: str) -> str:
    """Append the GS1 mod-10 check digit to a 12-digit body."""
    total = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(body12))
    return body12 + str((10 - total % 10) % 10)


SUPPLIER_HEADER = [
    "Supplier Code",
    " Legal Name ",  # stray spaces on purpose: auto-mapping must still find it
    "HQ Country",
    "Role",
    "VAT number",
    "DUNS",
    "Other names",
    "Registered address",
    "City",
    "Ships from",
]

SUPPLIERS = [
    # Golden case 1 (clean): German manufacturer, consistent data.
    ["S-001", "Quorvane Components GmbH", "DE", "Manufacturer", "DE 293 847 561", "314159265",
     "Quorvane GmbH; QUORVANE COMPONENTS", "Werkstrasse 14", "Kassel", "DE"],
    # Golden case 2 (trader confusion): Irish trader that ships from the Netherlands.
    ["S-002", "Tessaline Trading Ltd", "Ireland", "Trading company", "IE 9876543 W", "271828182",
     "Tessaline Trading Limited", "4 Harbour Quay", "Cork", "Netherlands"],
    ["S-003", "Velmora Precision Co., Ltd.", "Viet Nam", "Manufacturer", "", "161803398",
     "Velmora Precision Company", "Lot 12, Song Lam Industrial Park", "Bac Ninh", "VN"],
    # Golden case 3 (conflicting paperwork): Chinese manufacturer.
    ["S-004", "Tecvoro Electronics (Jinhua) Co., Ltd.", "CN", "Manufacturer", "", "141421356",
     "Tecvoro Electronics", "88 Wuyi Road", "Jinhua", "CN"],
    # DUNS has 8 digits -> warning.
    ["S-005", "Brask & Ode S.A.", "ES", "Distributor", "ESA12345678", "17320508",
     "", "Calle Mayor 7", "Zaragoza", "ES"],
    ["S-006", "Hörnvik Metall AB", "SE", "Manufacturer", "SE556677889901", "223606797",
     "Hornvik Metall", "Smidesvägen 3", "Västerås", "SE"],
    ["S-007", "Ultramere Supply Inc.", "USA", "Wholesaler", "", "264575131",
     "", "1200 Lakeview Ave", "Columbus", "US"],
    ["S-008", "Calderyn Plastics Sp. z o.o.", "PL", "manufacturer", "PL 525-000-12-34", "",
     "", "ul. Polna 21", "Poznan", "PL"],
    # Hidden broker: role word "broker" -> trader.
    ["S-009", "Norrafield Logistics B.V.", "the Netherlands", "Broker", "NL001234567B01", "",
     "", "Havenweg 9", "Rotterdam", "NL"],
    # Empty HQ country -> warning; role "Agent" not recognised -> warning.
    ["S-010", "Kestovar Industrial Pte. Ltd.", "", "Agent", "", "",
     "", "", "", "SG"],
    # A completely blank row: the importer skips it silently.
    [""] * 10,
    # Duplicate supplier code (different spelling of S-003) -> error.
    ["S-003", "Velmora Precision Company Limited", "VN", "Manufacturer", "", "",
     "", "", "", "VN"],
    # Missing legal name -> error.
    ["S-011", "", "IT", "Manufacturer", "", "", "", "", "", "IT"],
    # Unknown country code -> error.
    ["S-012", "Pellumbra Tools Srl", "XX", "Manufacturer", "", "", "", "", "", "IT"],
]  # fmt: skip

PRODUCT_HEADER = [
    "Item code",
    "Product name",
    "Description",
    "Mfr part no",
    "EAN",
    "HS code",
    "Vendor ID",
    "Relationship",
    "Country of origin",
]

# "Country of origin" as the made-up ERP records it. Most rows are empty (normal for
# ERP exports). PRD-2002 is planted: the ERP copied the trader's HQ country (IE) into
# the origin field, although the goods are made in Viet Nam -> rule R003.
RECORDED_ORIGIN = {"PRD-1001": "DE", "PRD-1002": "DE", "PRD-2002": "IE", "PRD-2003": "VN"}


def products() -> list[list[str]]:
    rows = [
        # sku, name, description, mpn, gtin, hs, supplier, relation
        ["PRD-1001", "Brushless DC motor 24V", "60 W BLDC motor, IP54", "QC-BL60-24", "", "8501.31",
         "S-001", "manufactures"],
        ["PRD-1002", "Motor mounting bracket", "Steel bracket for BL60", "QC-MB60", "", "7326.90",
         "S-001", "manufactures"],
        ["PRD-1003", "Gearbox 10:1", "Planetary gearbox", "QC-PG10", "", "8483.40",
         "S-001", "manufactures"],
        ["PRD-2001", "Stepper driver board", "2-phase driver, 4 A", "VP-SD4A", "", "8504.40.90",
         "S-002", "sells"],
        ["PRD-2002", "Linear guide rail 500 mm", "Hardened steel rail", "VP-LG500", "", "8482.99",
         "S-002", "sells"],
        ["PRD-2003", "Ball bearing 6204", "Deep-groove bearing", "VP-6204-2RS", "", "8482.10",
         "S-003", "manufactures"],
        ["PRD-3001", "Power supply 48V 10A", "Enclosed switching PSU", "TV-PS4810", "", "8504.40",
         "S-004", "manufactures"],
        ["PRD-3002", "Control cable 4x0.75", "Shielded, per 100 m", "TV-CC475", "", "8544.49",
         "S-004", "manufactures"],
        ["PRD-3003", "Cable gland M20", "Nylon, IP68", "TV-CGM20", "", "3926.90",
         "S-004", "manufactures"],
        ["PRD-4001", "Aluminium profile 40x40", "6 m bar", "BO-AP4040", "", "7604.29",
         "S-005", "distributes"],
        ["PRD-4002", "T-slot nut M6", "Pack of 100", "BO-TN6", "", "7318.16",
         "S-005", "distributes"],
        ["PRD-5001", "Steel shaft 20 mm", "Ground, h6", "HM-SH20", "", "7228.50",
         "S-006", "manufactures"],
        ["PRD-5002", "Shaft coupling 20/20", "Jaw coupling", "HM-JC2020", "", "8483.60",
         "S-006", "manufactures"],
        ["PRD-6001", "Industrial enclosure", "IP66 steel enclosure", "US-EN600", "", "8538.10",
         "S-007", "sells"],
        ["PRD-7001", "Injection-moulded housing", "ABS, grey", "CP-HSG01", "", "3926.90.97",
         "S-008", "manufactures"],
        ["PRD-7002", "Cable tie 200 mm", "Pack of 500", "CP-CT200", "", "3926.90",
         "S-008", "manufactures"],
        ["PRD-8001", "Pallet of mixed fasteners", "Consolidated shipment", "NF-MIX01", "", "7318.15",
         "S-009", "sells"],
        ["PRD-9001", "Sensor bracket kit", "Stainless", "KI-SBK", "", "7326.90",
         "S-010", "sells"],
        # HS code as text placeholder -> error.
        ["PRD-9002", "Proximity sensor M12", "Inductive, PNP", "KI-PX12", "", "TBD",
         "S-010", "sells"],
        # Unknown supplier -> warning, imported without a link.
        ["PRD-9003", "Emergency stop button", "40 mm mushroom head", "ZZ-ES40", "", "8536.50",
         "S-099", "sells"],
        # Missing product name -> error.
        ["PRD-9004", "", "Spare part", "QC-SP01", "", "8503.00", "S-001", "sells"],
        # Duplicate SKU (lower-case variant of PRD-1001) -> error.
        ["prd-1001", "BLDC motor 24V (old listing)", "", "QC-BL60-24", "", "8501.31",
         "S-001", "manufactures"],
        # Relationship word not allowed -> error.
        ["PRD-9005", "Terminal block 2.5 mm²", "DIN-rail, grey", "TV-TB25", "", "8536.90",
         "S-004", "supplies"],
        # No supplier at all: fine, imported without a link.
        ["PRD-9006", "Spiral wrap 10 mm", "Per 25 m", "", "", "3917.32", "", ""],
    ]  # fmt: skip
    # Valid EAN-13s with a restricted-circulation prefix (20...), one per product.
    for i, row in enumerate(rows, start=1):
        row[4] = gtin13(f"20000000{i:04d}")
    # A wrong check digit -> warning.
    good = rows[1][4]
    rows[1][4] = good[:-1] + str((int(good[-1]) + 1) % 10)
    for row in rows:
        row.append(RECORDED_ORIGIN.get(row[0], ""))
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
    ws.append(["Demo data - fictional. Exported from a made-up ERP."])  # title row above header
    ws.append([])
    ws.append(PRODUCT_HEADER)
    for row in products():
        ws.append(row)
    notes = wb.create_sheet("Notes")
    notes.append(["This sheet is not imported. Only the first sheet is read by default."])
    # Fixed metadata so the file is byte-stable between runs (except the zip timestamps).
    wb.properties.creator = "OriginIQ demo generator"
    wb.save(path)


def main() -> None:
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    write_suppliers_csv(DEMO_DIR / "suppliers.csv")
    write_products_xlsx(DEMO_DIR / "products.xlsx")
    print(f"Wrote {DEMO_DIR / 'suppliers.csv'} and {DEMO_DIR / 'products.xlsx'}")


if __name__ == "__main__":
    main()
