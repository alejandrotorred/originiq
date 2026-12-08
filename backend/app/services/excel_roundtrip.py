"""Build a corrected copy of the person's own spreadsheet (D-044). No database here.

The person's Excel stays their master copy. After an import is checked, OriginIQ opens
a copy of the uploaded file and marks it up:

- yellow: a value OriginIQ saved in a standard form ("Spain" -> "ES"), written back;
- red: an error, so the row was not saved;
- orange: a warning worth a look (nothing changed).

Every coloured cell gets a note saying before / after / why, and a sheet "OriginIQ"
lists everything in one table. The original upload is never changed: the result is
always a new file.

Safety: every value is written as text (data_type "s"), so nothing written can turn
into a formula; a cell that already holds a formula is never overwritten.
"""

import io
import re
import zipfile
from dataclasses import dataclass
from datetime import date
from pathlib import PurePath
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.cell.cell import Cell
from openpyxl.comments import Comment
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.worksheet import Worksheet

from app.i18n import render, t
from app.services.normalize import clean_text
from app.services.spreadsheet import CSV_SHEET_NAME, _check_zip_size, _read_csv

# Rewriting loads the whole workbook (every sheet) into memory; above this many cells,
# counted across all sheets before loading, we refuse.
MAX_CELLS = 250_000
# A cell in the sheet XML: <c ...>, <c>, <c/>, also with any namespace prefix (<x:c ...>).
# Deliberately loose: counting too many only refuses earlier, never lets more through.
_CELL_TAG = re.compile(rb"<(?:[^\s<>/:]+:)?c[\s>/]")
_CHUNK = 1024 * 1024

# Fields where OriginIQ writes its standard form back into the file, and why. Only real
# standards: ISO country codes, and codes in capitals (so "prd-1001" and "PRD-1001" are
# not two products). Role and relation words stay in the person's own vocabulary.
WRITE_BACK: dict[str, dict[str, str]] = {
    "suppliers": {
        "supplier_code": "fix.why.code",
        "hq_country": "fix.why.country",
        "ship_from_country": "fix.why.country",
    },
    "products": {
        "sku": "fix.why.code",
        "supplier_code": "fix.why.code",
        "origin_country_recorded": "fix.why.country",
    },
}

FILLS = {
    "error": PatternFill("solid", start_color="F8CBCB"),
    "written": PatternFill("solid", start_color="FFF2A8"),
    "warning": PatternFill("solid", start_color="FAD7A8"),
}
# When one cell has several marks, the strongest colour wins.
STRENGTH = {"error": 3, "written": 2, "formula": 2, "warning": 1}


class CorrectionProblem(ValueError):
    """The corrected copy cannot be built. The message is safe to show."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass
class Mark:
    """One thing to show on one cell (and as one line of the OriginIQ sheet)."""

    row: int
    column: str | None
    kind: str  # written | formula | error | warning
    before: str | None
    after: str | None
    note: str


def plan_marks(
    kind: str,
    mapping: dict[str, str],
    raw_rows: list[dict[str, Any]],
    report: dict[str, Any],
    locale: str,
) -> list[Mark]:
    """Decide every change and note from the validation report (pure, easy to test)."""
    raw_by_row = {r["row"]: r["values"] for r in raw_rows}
    marks: list[Mark] = []
    for result in report["rows"]:
        values = raw_by_row.get(result["row"], {})
        written: set[str] = set()
        if result["valid"]:
            for field, why in WRITE_BACK[kind].items():
                column = mapping.get(field)
                before = clean_text(values.get(column)) if column else None
                after = result["clean"].get(field)
                if before is None or not after or after == before:
                    continue
                if why == "fix.why.country" and before.upper() == after:
                    continue  # "de" -> "DE" is only capitals: not worth a note
                note = t(locale, "fix.written", before=before, after=after, why=t(locale, why))
                marks.append(Mark(result["row"], column, "written", before, str(after), note))
                written.add(column)
        for issue in result["issues"]:
            if issue["column"] in written:
                continue  # "'Spain' read as ES": the yellow note already says it
            message = render(issue["msg"], locale) if issue.get("msg") else issue["message"]
            severity = issue["severity"]
            before = clean_text(values.get(issue["column"])) if issue["column"] else None
            note = t(locale, f"fix.{severity}", message=message)
            marks.append(Mark(result["row"], issue["column"], severity, before, None, note))
    return marks


def build_corrected_copy(
    *,
    file_name: str,
    data: bytes,
    sheet_name: str | None,
    columns: list[str],
    marks: list[Mark],
    locale: str,
    today: date | None = None,
) -> tuple[bytes, str]:
    """Return (xlsx bytes, file name) of the marked-up copy."""
    workbook, sheet = _open_copy(file_name, data, sheet_name)
    strongest: dict[str, str] = {}  # cell coordinate -> strongest mark kind so far
    lines = [_apply(sheet, columns, mark, locale, strongest) for mark in marks]
    _add_summary_sheet(workbook, sheet.title, lines, file_name, locale, today or date.today())
    out = io.BytesIO()
    workbook.save(out)
    stem = PurePath(file_name).stem or "import"
    return out.getvalue(), f"{stem}_{t(locale, 'fix.file_suffix')}.xlsx"


def check_size(row_count: int, column_count: int) -> None:
    if row_count * max(column_count, 1) > MAX_CELLS:
        raise CorrectionProblem(
            "too_big_to_correct",
            f"The file is too large for a corrected copy (over {MAX_CELLS} cells).",
        )


def _open_copy(file_name: str, data: bytes, sheet_name: str | None) -> tuple[Workbook, Worksheet]:
    if file_name.lower().endswith(".csv"):
        # A CSV cannot hold colours or notes, so the copy is an .xlsx with the same rows.
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = CSV_SHEET_NAME
        for r, row in enumerate(_read_csv(data), start=1):
            for c, value in enumerate(row, start=1):
                text = clean_text(value)
                if text is not None:
                    _write_text(sheet.cell(row=r, column=c), text)
        return workbook, sheet
    try:
        _check_zip_size(data)  # same zip-bomb check as on upload
    except Exception as exc:
        raise CorrectionProblem(
            "unreadable_copy", "The stored file could not be opened again."
        ) from exc
    _check_workbook_cells(data)  # every sheet counts, not only the imported one
    try:
        workbook = load_workbook(io.BytesIO(data))  # full mode: keeps formulas and styles
    except Exception as exc:  # openpyxl raises many types for broken files
        raise CorrectionProblem(
            "unreadable_copy", "The stored file could not be opened again."
        ) from exc
    if sheet_name and sheet_name in workbook.sheetnames:
        return workbook, workbook[sheet_name]
    return workbook, workbook.worksheets[0]


def count_cells(data: bytes, limit: int = MAX_CELLS) -> int:
    """Count cell tags by streaming every part of the archive, without building
    anything. Stops counting once past the limit.

    Every part counts, not only xl/worksheets/*.xml: a workbook's relationships can
    put a sheet under any name, and openpyxl follows them. Counting extra parts can
    only over-count, which is the safe direction. The upload's zip-bomb check
    (50 MB unpacked) bounds how much is read."""
    total = 0
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            with archive.open(name) as stream:
                tail = b""
                while chunk := stream.read(_CHUNK):
                    block = tail + chunk
                    # Keep the last bytes for the next round, so a tag split between two
                    # chunks is counted once (only tags that start before the cut count).
                    cut = max(len(block) - 32, 0)
                    total += sum(1 for m in _CELL_TAG.finditer(block) if m.start() < cut)
                    tail = block[cut:]
                    if total > limit:
                        return total
                total += len(_CELL_TAG.findall(tail))
    return total


def _check_workbook_cells(data: bytes) -> None:
    try:
        total = count_cells(data)
    except (zipfile.BadZipFile, OSError) as exc:
        raise CorrectionProblem(
            "unreadable_copy", "The stored file could not be opened again."
        ) from exc
    if total > MAX_CELLS:
        raise CorrectionProblem(
            "too_big_to_correct",
            f"The file is too large for a corrected copy (over {MAX_CELLS} cells).",
        )


def _write_text(cell: Cell, text: str) -> None:
    cell.value = text
    cell.data_type = "s"  # text, even if it starts with "=": never a formula


def _apply(
    sheet: Worksheet, columns: list[str], mark: Mark, locale: str, strongest: dict[str, str]
) -> Mark:
    if mark.column is None or mark.column not in columns:
        return mark  # listed on the OriginIQ sheet only
    cell = sheet.cell(row=mark.row, column=columns.index(mark.column) + 1)
    if mark.kind == "written":
        if cell.data_type == "f":
            note = t(locale, "fix.formula", after=mark.after)
            mark = Mark(mark.row, mark.column, "formula", mark.before, mark.after, note)
        else:
            _write_text(cell, mark.after or "")
    _add_note(cell, mark.note)
    current = strongest.get(cell.coordinate)
    if current is None or STRENGTH[mark.kind] > STRENGTH[current]:
        cell.fill = _fill(mark.kind)
        strongest[cell.coordinate] = mark.kind
    return mark


def _fill(kind: str) -> PatternFill:
    return FILLS["written" if kind == "formula" else kind]


def _add_note(cell: Cell, text: str) -> None:
    if cell.comment is not None:
        text = f"{cell.comment.text}\n\n{text}"
    comment = Comment(text, "OriginIQ")
    comment.width, comment.height = 320, 120
    cell.comment = comment


def _unique_title(workbook: Workbook, title: str) -> str:
    n, candidate = 1, title
    while candidate in workbook.sheetnames:
        n += 1
        candidate = f"{title} ({n})"
    return candidate


def _add_summary_sheet(
    workbook: Workbook,
    data_sheet: str,
    marks: list[Mark],
    file_name: str,
    locale: str,
    today: date,
) -> None:
    sheet = workbook.create_sheet(_unique_title(workbook, t(locale, "fix.sheet.title")))
    intro = t(locale, "fix.sheet.intro", file=file_name, date=today.isoformat())
    _write_text(sheet.cell(row=1, column=1), intro)
    sheet.cell(row=1, column=1).font = Font(bold=True)
    headers = ["sheet", "row", "column", "kind", "before", "after", "note"]
    for c, key in enumerate(headers, start=1):
        cell = sheet.cell(row=3, column=c)
        _write_text(cell, t(locale, f"fix.col.{key}"))
        cell.font = Font(bold=True)
    if not marks:
        _write_text(sheet.cell(row=4, column=1), t(locale, "fix.sheet.none"))
    for r, mark in enumerate(sorted(marks, key=lambda m: (m.row, m.column or "")), start=4):
        values = [
            data_sheet,
            str(mark.row),
            mark.column or "",
            t(locale, f"fix.kind.{mark.kind}"),
            mark.before or "",
            mark.after or "",
            re.sub(r"^OriginIQ[,:] ?", "", mark.note),
        ]
        for c, value in enumerate(values, start=1):
            cell = sheet.cell(row=r, column=c)
            _write_text(cell, value)
            if c == 4:
                cell.fill = _fill(mark.kind)
    for letter, width in zip("ABCDEFG", (14, 6, 22, 24, 22, 16, 70), strict=True):
        sheet.column_dimensions[letter].width = width
