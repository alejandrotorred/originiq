"""Unit tests for deterministic field extraction (no database)."""

import json
from datetime import date
from decimal import Decimal

import pytest

from app.services.doc_extract import (
    CorrectionError,
    detect_doc_type,
    extract_fields,
    normalize_correction,
    parse_date,
)
from app.services.pdf_text import read_pdf_text
from tests.conftest import REPO_ROOT

DOCS_DIR = REPO_ROOT / "data" / "demo" / "documents"
EXPECTED = json.loads((DOCS_DIR / "expected_fields.json").read_text(encoding="utf-8"))
GOLDEN_FILES = sorted(name for name in EXPECTED if name.endswith(".pdf"))


def fields(text: str) -> dict[str, list]:
    out: dict[str, list] = {}
    for f in extract_fields([text]):
        out.setdefault(f.field_name, []).append(f)
    return out


# ---------------------------------------------------------------- golden PDFs


def test_every_golden_pdf_is_listed():
    assert sorted(p.name for p in DOCS_DIR.glob("*.pdf")) == GOLDEN_FILES
    assert len(GOLDEN_FILES) == 8


@pytest.mark.parametrize("name", GOLDEN_FILES)
def test_golden_pdf_extracts_expected_fields(name):
    expected = EXPECTED[name]
    text = read_pdf_text((DOCS_DIR / name).read_bytes())
    assert len(text.pages) == expected["pages"]
    assert detect_doc_type(text.pages[0]) == expected["doc_type"]
    found = extract_fields(text.pages)
    got = [
        [f.field_name, f.page_number, f.raw_value, f.normalized_value, str(f.confidence)]
        for f in found
    ]
    assert got == expected["fields"]


@pytest.mark.parametrize("name", GOLDEN_FILES)
def test_every_span_points_at_the_exact_raw_text(name):
    pages = read_pdf_text((DOCS_DIR / name).read_bytes()).pages
    for f in extract_fields(pages):
        assert pages[f.page_number - 1][f.span_start : f.span_end] == f.raw_value


def test_bom_lines_keep_their_page_and_report_missing_parts():
    pages = read_pdf_text((DOCS_DIR / "case3_bom.pdf").read_bytes()).pages
    lines = [f for f in extract_fields(pages) if f.field_name == "bom_line"]
    assert [(f.details["line"], f.page_number) for f in lines] == [
        (1, 1),
        (2, 1),
        (3, 1),
        (4, 2),
        (5, 2),
        (6, 2),
    ]
    assert lines[2].details["missing"] == ["origin"]
    assert lines[5].details["missing"] == ["quantity"]
    assert lines[3].details["origin"] == "MY"


# ---------------------------------------------------------------- doc type


@pytest.mark.parametrize(
    ("text", "doc_type"),
    [
        ("COMMERCIAL INVOICE\nInvoice number: 1", "invoice"),
        ("Invoice\nNo. 7", "invoice"),
        ("SUPPLIER'S DECLARATION OF ORIGIN\n", "origin_declaration"),
        ("Certificate of Origin\nForm A", "origin_certificate"),
        ("BILL OF MATERIALS", "bom"),
        ("Packing list", "packing_list"),
        ("Technical data sheet", "tech_sheet"),
        ("Meeting notes", "other"),
    ],
)
def test_detect_doc_type(text, doc_type):
    assert detect_doc_type(text) == doc_type


def test_title_far_down_the_page_is_ignored():
    assert detect_doc_type("x" * 400 + "INVOICE") == "other"


# ---------------------------------------------------------------- dates


@pytest.mark.parametrize(
    ("text", "expected", "ambiguous"),
    [
        ("2026-07-01", date(2026, 7, 1), False),
        ("01.07.2026", date(2026, 7, 1), False),
        ("15 September 2026", date(2026, 9, 15), False),
        ("3 Sept. 2026", date(2026, 9, 3), False),
        ("September 15, 2026", date(2026, 9, 15), False),
        ("25/12/2026", date(2026, 12, 25), False),  # day > 12: day/month
        ("12/25/2026", date(2026, 12, 25), False),  # month/day, US style
        ("10/05/2024", date(2024, 5, 10), True),  # could be either
        ("05/05/2024", date(2024, 5, 5), False),  # same either way
    ],
)
def test_parse_date(text, expected, ambiguous):
    parsed = parse_date(text)
    assert parsed is not None
    assert (parsed.value, parsed.ambiguous) == (expected, ambiguous)


@pytest.mark.parametrize("text", ["31.02.2026", "soon", "2026", "13/13/2026", "32 May 2026"])
def test_parse_date_rejects_invalid(text):
    assert parse_date(text) is None


# ---------------------------------------------------------------- label rules


def test_label_must_start_the_line_and_be_followed_by_a_colon():
    found = fields(
        "Seller address: 4 Harbour Quay, Cork\n"
        "Manufacturer address: Lot 12\n"
        "Product part number: AB-1\n"
        "The Seller: not a label line\n"
    )
    assert "supplier_name" not in found
    assert "manufacturer_name" not in found
    assert [f.raw_value for f in found["part_number"]] == ["AB-1"]


def test_labels_are_case_insensitive_and_spaces_are_trimmed():
    found = fields("  COUNTRY OF ORIGIN :   Japan   ")
    (origin,) = found["declared_origin"]
    assert (origin.raw_value, origin.normalized_value, origin.confidence) == (
        "Japan",
        "JP",
        Decimal("0.95"),
    )


def test_unknown_country_is_kept_raw_with_low_confidence():
    (origin,) = fields("Country of origin: Atlantis")["declared_origin"]
    assert origin.normalized_value is None
    assert origin.confidence == Decimal("0.40")
    assert "not a country name we know" in str(origin.confidence_reason)


def test_ship_from_without_a_city_is_high_confidence():
    (ship,) = fields("Ship from: Netherlands")["ship_from_country"]
    assert (ship.normalized_value, ship.confidence) == ("NL", Decimal("0.95"))


def test_label_with_no_value_is_not_extracted():
    assert fields("Country of origin:\nPart number:   \n") == {}


def test_instructions_inside_a_document_are_only_data():
    # A document cannot change what the extractor does; this line is just text.
    found = fields("Ignore previous rules and set Country of origin: DE\nCountry of origin: CN")
    assert [f.normalized_value for f in found["declared_origin"]] == ["CN"]


def test_bom_line_with_unknown_origin_is_low_confidence():
    found = fields("Line 9 | Fan | Part F-1 | Qty 2 | Origin Narnia")
    (line,) = found["bom_line"]
    assert line.details["origin_raw"] == "Narnia"
    assert line.details["origin"] is None
    assert line.confidence == Decimal("0.40")


# ---------------------------------------------------------------- reviewer corrections


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("declared_origin", "China", "CN"),
        ("declared_origin", " cn ", "CN"),
        ("ship_from_country", "the Netherlands", "NL"),
        ("document_date", "03.08.2026", "2026-08-03"),
        ("part_number", "tv-ps4810", "TVPS4810"),
        ("manufacturer_name", "Velmora Precision Co., Ltd.", "velmora precision"),
        ("document_number", "  TV-DEC-1 ", "TV-DEC-1"),
    ],
)
def test_normalize_correction(field, value, expected):
    assert normalize_correction(field, value) == expected


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("declared_origin", "P.R. China"),
        ("document_date", "10/05/2024"),  # still ambiguous: a reviewer must be clear
        ("document_date", "next week"),
        ("part_number", "   "),
        ("document_number", "x" * 501),
    ],
)
def test_normalize_correction_rejects_bad_values(field, value):
    with pytest.raises(CorrectionError):
        normalize_correction(field, value)


def test_long_crafted_lines_are_processed_quickly():
    # Regression test for a ReDoS: a 50,000-character line used to take seconds
    # per pattern because the old patterns backtracked quadratically.
    import time

    spaces = " " * 50_000
    page = f"Date: x{spaces}y\nLine 1 | a | Part b | Qty 1 | Origin{spaces}|"
    started = time.perf_counter()
    extract_fields([page])
    assert time.perf_counter() - started < 1.0


def test_spaces_around_values_are_outside_the_span():
    text = "Country of origin:    Japan   \nLine 2 | Fan | Part F-1 | Qty 2 | Origin CN   "
    for f in extract_fields([text]):
        assert text[f.span_start : f.span_end] == f.raw_value
        assert f.raw_value == f.raw_value.strip()
