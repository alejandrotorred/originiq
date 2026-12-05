"""Read an uploaded CSV or XLSX file into plain rows (no database, no business rules).

Safety notes:
- Size and row limits stop huge files from filling memory.
- XLSX is opened read-only with data_only=True: we read the last saved value of a
  cell and never evaluate formulas or run macros.
"""

import csv
import io
from dataclasses import dataclass, field
from typing import Any

from openpyxl import load_workbook

from app.services.normalize import clean_text

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_ROWS = 5000
CSV_SHEET_NAME = "csv"


class SpreadsheetError(ValueError):
    """The file cannot be read as a spreadsheet. The message is safe to show."""


@dataclass
class ParsedSheet:
    sheet_name: str
    columns: list[str]
    # Each row keeps its 1-based row number in the original file, for provenance.
    rows: list[dict[str, Any]] = field(default_factory=list)


def parse_spreadsheet(file_name: str, data: bytes, sheet: str | None = None) -> ParsedSheet:
    if len(data) == 0:
        raise SpreadsheetError("The file is empty.")
    if len(data) > MAX_FILE_BYTES:
        raise SpreadsheetError(f"The file is larger than {MAX_FILE_BYTES // (1024 * 1024)} MB.")

    lower = file_name.lower()
    if lower.endswith(".csv"):
        sheet_name, raw_rows = CSV_SHEET_NAME, _read_csv(data)
    elif lower.endswith(".xlsx"):
        # XLSX files are ZIP archives; they always start with "PK".
        if not data.startswith(b"PK"):
            raise SpreadsheetError("The file is not a valid .xlsx workbook.")
        sheet_name, raw_rows = _read_xlsx(data, sheet)
    else:
        raise SpreadsheetError("Only .csv and .xlsx files are supported.")

    return _to_parsed(sheet_name, raw_rows)


def _read_csv(data: bytes) -> list[list[Any]]:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")  # common for Excel "Save as CSV"
    sample = text[:4096]
    try:
        dialect: type[csv.Dialect] | csv.Dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    return list(csv.reader(io.StringIO(text), dialect))


def _read_xlsx(data: bytes, sheet: str | None) -> tuple[str, list[list[Any]]]:
    try:
        workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:  # openpyxl raises many types for broken files
        raise SpreadsheetError("The file is not a valid .xlsx workbook.") from exc
    try:
        if sheet is None:
            worksheet = workbook.worksheets[0]
        elif sheet in workbook.sheetnames:
            worksheet = workbook[sheet]
        else:
            raise SpreadsheetError(f"Sheet '{sheet}' was not found.")
        rows = []
        for row in worksheet.iter_rows(values_only=True):
            rows.append(list(row))
            if len(rows) > MAX_ROWS + 50:  # stop early; the exact limit is checked later
                break
        return worksheet.title, rows
    finally:
        workbook.close()


def _to_parsed(sheet_name: str, raw_rows: list[list[Any]]) -> ParsedSheet:
    # The header is the first row with at least two filled cells. This skips a
    # one-cell title line ("Export from ERP, 2026-12-01") above the real header.
    filled = [sum(1 for v in row if clean_text(v)) for row in raw_rows]
    header_index = next((i for i, n in enumerate(filled) if n >= 2), None)
    if header_index is None:
        header_index = next((i for i, n in enumerate(filled) if n >= 1), None)
    if header_index is None:
        raise SpreadsheetError("No header row was found.")

    columns = _unique_headers(raw_rows[header_index])
    parsed = ParsedSheet(sheet_name=sheet_name, columns=columns)
    for offset, row in enumerate(raw_rows[header_index + 1 :], start=header_index + 2):
        values = {col: _cell(row[i]) if i < len(row) else None for i, col in enumerate(columns)}
        if not any(v is not None for v in values.values()):
            continue  # skip blank rows silently
        parsed.rows.append({"row": offset, "values": values})
        if len(parsed.rows) > MAX_ROWS:
            raise SpreadsheetError(f"The file has more than {MAX_ROWS} data rows.")
    if not parsed.rows:
        raise SpreadsheetError("The file has a header but no data rows.")
    return parsed


def _cell(value: Any) -> str | None:
    """Every cell becomes trimmed text (or None). Validation decides types later."""
    if isinstance(value, float) and value.is_integer():
        value = int(value)  # Excel stores 4006381333931 as 4006381333931.0
    return clean_text(value)


def _unique_headers(row: list[Any]) -> list[str]:
    seen: dict[str, int] = {}
    headers = []
    for i, value in enumerate(row, start=1):
        name = clean_text(value) or f"Column {i}"
        if name in seen:
            seen[name] += 1
            name = f"{name} ({seen[name]})"
        else:
            seen[name] = 1
        headers.append(name)
    # Drop trailing unnamed columns (Excel often reports empty columns at the end).
    while headers and headers[-1].startswith("Column ") and headers[-1] == f"Column {len(headers)}":
        headers.pop()
    return headers
