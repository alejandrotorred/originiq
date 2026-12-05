import io
import zipfile

import pytest
from openpyxl import Workbook

from app.services.spreadsheet import (
    MAX_COLUMNS,
    MAX_FILE_BYTES,
    MAX_ROWS,
    MAX_UNZIPPED_BYTES,
    SpreadsheetError,
    parse_spreadsheet,
)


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


def test_rows_keep_only_filled_cells():
    parsed = parse_spreadsheet("x.csv", b"Code,Name,City\nS-1,,Kassel\n")
    assert parsed.rows[0]["values"] == {"Code": "S-1", "City": "Kassel"}


def test_too_many_columns_is_rejected():
    header = ",".join(f"c{i}" for i in range(MAX_COLUMNS + 1))
    with pytest.raises(SpreadsheetError, match="columns"):
        parse_spreadsheet("x.csv", f"{header}\n1,2\n".encode())


def test_wide_rows_under_a_narrow_header_are_cut_to_the_column_limit():
    wide_row = ",".join(["x"] * 5000)
    parsed = parse_spreadsheet("x.csv", f"a,b\n{wide_row}\n".encode())
    assert parsed.rows[0]["values"] == {"a": "x", "b": "x"}


def test_millions_of_blank_lines_are_rejected_not_skipped():
    with pytest.raises(SpreadsheetError, match=f"more than {MAX_ROWS}"):
        parse_spreadsheet("x.csv", b"a,b\n1,2\n" + b"\n" * (MAX_ROWS + 2000))


def test_xlsx_zip_bomb_is_rejected_before_opening():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("xl/worksheets/sheet1.xml", b"0" * (MAX_UNZIPPED_BYTES + 1))
    data = buf.getvalue()
    assert len(data) < MAX_FILE_BYTES  # small on disk, huge when unpacked
    with pytest.raises(SpreadsheetError, match="too large when unpacked"):
        parse_spreadsheet("x.xlsx", data)
