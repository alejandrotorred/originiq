import io

import pytest
from openpyxl import Workbook

from app.services.spreadsheet import MAX_FILE_BYTES, SpreadsheetError, parse_spreadsheet


def xlsx_bytes(rows, extra_sheet=False) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Main"
    for row in rows:
        ws.append(row)
    if extra_sheet:
        other = wb.create_sheet("Other")
        other.append(["a", "b"])
        other.append([1, 2])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_csv_keeps_original_row_numbers_and_skips_blank_rows():
    data = b"Code,Name\nS-1,Alpha\n,\nS-2,  Beta  \n"
    parsed = parse_spreadsheet("x.csv", data)
    assert parsed.sheet_name == "csv"
    assert parsed.columns == ["Code", "Name"]
    assert [r["row"] for r in parsed.rows] == [2, 4]
    assert parsed.rows[1]["values"] == {"Code": "S-2", "Name": "Beta"}


def test_csv_semicolon_delimiter_and_bom():
    data = "\ufeffCode;Name\nS-1;Älpha\n".encode()
    parsed = parse_spreadsheet("x.csv", data)
    assert parsed.columns == ["Code", "Name"]
    assert parsed.rows[0]["values"]["Name"] == "Älpha"


def test_csv_cp1252_fallback():
    parsed = parse_spreadsheet("x.csv", "Code,Name\nS-1,Hörnvik\n".encode("cp1252"))
    assert parsed.rows[0]["values"]["Name"] == "Hörnvik"


def test_duplicate_and_empty_headers_get_unique_names():
    parsed = parse_spreadsheet("x.csv", b"Name,,Name\na,b,c\n")
    assert parsed.columns == ["Name", "Column 2", "Name (2)"]


def test_xlsx_skips_title_line_and_converts_whole_floats():
    data = xlsx_bytes([["Export title"], [], ["SKU", "EAN"], ["P-1", 4006381333931.0]])
    parsed = parse_spreadsheet("x.xlsx", data)
    assert parsed.columns == ["SKU", "EAN"]
    assert parsed.rows == [{"row": 4, "values": {"SKU": "P-1", "EAN": "4006381333931"}}]


def test_xlsx_reads_named_sheet():
    data = xlsx_bytes([["x", "y"], [1, 2]], extra_sheet=True)
    assert parse_spreadsheet("x.xlsx", data, sheet="Other").columns == ["a", "b"]
    with pytest.raises(SpreadsheetError, match="not found"):
        parse_spreadsheet("x.xlsx", data, sheet="Missing")


@pytest.mark.parametrize(
    ("name", "data", "message"),
    [
        ("x.csv", b"", "empty"),
        ("x.txt", b"a,b\n1,2", "Only .csv and .xlsx"),
        ("x.xlsx", b"not a zip", "not a valid .xlsx"),
        ("x.xlsx", b"PK\x03\x04broken", "not a valid .xlsx"),
        ("x.csv", b"a,b\n", "no data rows"),
        ("x.csv", b"\n\n", "No header"),
        ("x.csv", b"a" * (MAX_FILE_BYTES + 1), "larger than"),
    ],
)
def test_rejects_bad_files(name, data, message):
    with pytest.raises(SpreadsheetError, match=message):
        parse_spreadsheet(name, data)
