"""Deterministic field extraction from document page text (pure functions, no database).

How it works, in plain words:
1. Guess the document type from the title on page 1 ("COMMERCIAL INVOICE" -> invoice).
2. On every page, look for lines shaped "Label: value" with labels we know
   (e.g. "Country of origin:"), and BOM lines shaped "Line N | ... | Part X | Qty Y | Origin Z".
3. For each value, record the page and the exact character span it came from, a
   normalised copy (ISO country code, ISO date, comparison key) and a confidence
   with a reason a person can read.

Confidence is a simple, explainable score, not a probability:
- 0.95  label found and the value was understood (e.g. "Germany" -> DE)
- 0.90  understood with one assumption (country taken from "Rotterdam, Netherlands")
- 0.70  understood, but it could mean something else (date 10/05/2024: May or October?)
- 0.40  label found but the value was not understood; a person must review it
The reviewer screen shows the reason next to every score.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any

from app.services.normalize import (
    clean_text,
    normalize_country,
    normalize_identifier,
    normalize_name,
)

EXTRACTOR_VERSION = "doc-rules-2"  # bump when patterns or scoring change

HIGH = Decimal("0.95")
ASSUMED = Decimal("0.90")
AMBIGUOUS = Decimal("0.70")
NOT_UNDERSTOOD = Decimal("0.40")
LOW_CONFIDENCE_BELOW = Decimal("0.80")  # below this, the screen marks a field "needs review"

# ---------------------------------------------------------------- document type

# Checked in order against the start of page 1 (upper case). First match wins.
DOC_TYPE_TITLES: list[tuple[str, tuple[str, ...]]] = [
    ("origin_certificate", ("CERTIFICATE OF ORIGIN",)),
    ("origin_declaration", ("DECLARATION OF ORIGIN", "ORIGIN DECLARATION")),
    ("bom", ("BILL OF MATERIALS",)),
    ("packing_list", ("PACKING LIST",)),
    ("tech_sheet", ("TECHNICAL DATA SHEET", "DATA SHEET", "DATASHEET")),
    ("invoice", ("COMMERCIAL INVOICE", "INVOICE")),
]
TITLE_ZONE_CHARS = 300


def detect_doc_type(first_page_text: str) -> str:
    head = first_page_text[:TITLE_ZONE_CHARS].upper()
    for doc_type, titles in DOC_TYPE_TITLES:
        if any(title in head for title in titles):
            return doc_type
    return "other"


# ---------------------------------------------------------------- value readers

MONTHS = {
    name: number
    for number, names in enumerate(
        [
            ("january", "jan"),
            ("february", "feb"),
            ("march", "mar"),
            ("april", "apr"),
            ("may",),
            ("june", "jun"),
            ("july", "jul"),
            ("august", "aug"),
            ("september", "sep", "sept"),
            ("october", "oct"),
            ("november", "nov"),
            ("december", "dec"),
        ],
        start=1,
    )
    for name in names
}


@dataclass(frozen=True)
class ParsedDate:
    value: date
    ambiguous: bool = False


def parse_date(text: str) -> ParsedDate | None:
    """Read the date formats seen on trade documents. None if not a valid date.

    - 2026-07-01 (ISO) and 01.07.2026 (dots = day.month.year in Europe): clear.
    - 15 September 2026 / September 15, 2026: clear.
    - 10/05/2024: slashes are used both ways (day/month in Europe, month/day in
      the US). If one part is above 12 the order is clear; if both are 12 or
      less we read it as day/month and mark it ambiguous.
    """
    s = text.strip().lower().rstrip(".")
    try:
        if m := re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s):
            return ParsedDate(date(int(m[1]), int(m[2]), int(m[3])))
        if m := re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", s):
            return ParsedDate(date(int(m[3]), int(m[2]), int(m[1])))
        if m := re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", s):
            a, b, year = int(m[1]), int(m[2]), int(m[3])
            if a > 12:
                return ParsedDate(date(year, b, a))  # day/month
            if b > 12:
                return ParsedDate(date(year, a, b))  # month/day
            return ParsedDate(date(year, b, a), ambiguous=a != b)
        m = re.fullmatch(r"(\d{1,2})\s+([a-z]+)\.?\s+(\d{4})", s)
        if m and (month := MONTHS.get(m[2])) is not None:
            return ParsedDate(date(int(m[3]), month, int(m[1])))
        m = re.fullmatch(r"([a-z]+)\.?\s+(\d{1,2}),?\s+(\d{4})", s)
        if m and (month := MONTHS.get(m[1])) is not None:
            return ParsedDate(date(int(m[3]), month, int(m[2])))
    except ValueError:  # e.g. 31.02.2026
        return None
    return None


@dataclass(frozen=True)
class Reading:
    """What a reader made of a raw value."""

    normalized: str | None
    confidence: Decimal
    reason: str
    details: dict[str, Any] | None = None


def read_text(raw: str, label: str) -> Reading:
    return Reading(clean_text(raw), HIGH, f'Found after the label "{label}:".')


def read_name(raw: str, label: str) -> Reading:
    key = normalize_name(raw)
    if not key:
        return Reading(None, NOT_UNDERSTOOD, f'"{label}:" is followed by no usable name.')
    return Reading(key, HIGH, f'Found after the label "{label}:". Normalised for matching.')


def read_identifier(raw: str, label: str) -> Reading:
    return Reading(
        normalize_identifier(raw),
        HIGH,
        f'Found after the label "{label}:". Spaces, dots and dashes removed for matching.',
    )


def read_country(raw: str, label: str) -> Reading:
    code = normalize_country(raw)
    if code is None:
        return Reading(
            None, NOT_UNDERSTOOD, f'"{raw}" after "{label}:" is not a country name we know.'
        )
    return Reading(code, HIGH, f'Found after the label "{label}:" and converted to ISO code.')


def read_place_country(raw: str, label: str) -> Reading:
    """ "Rotterdam, Netherlands" -> NL (the country is the last comma-separated part)."""
    last = raw.rsplit(",", 1)[-1]
    code = normalize_country(last)
    if code is None:
        return Reading(
            None, NOT_UNDERSTOOD, f'No known country at the end of "{raw}" after "{label}:".'
        )
    if "," not in raw:
        return Reading(code, HIGH, f'Found after the label "{label}:" and converted to ISO code.')
    return Reading(
        code, ASSUMED, f'Country taken from the last part of the place after "{label}:".'
    )


def read_date(raw: str, label: str) -> Reading:
    parsed = parse_date(raw)
    if parsed is None:
        return Reading(None, NOT_UNDERSTOOD, f'"{raw}" after "{label}:" is not a date we can read.')
    iso = parsed.value.isoformat()
    if parsed.ambiguous:
        return Reading(
            iso,
            AMBIGUOUS,
            f'"{raw}" could be day/month or month/day. Read as day/month ({iso}); please check.',
        )
    return Reading(iso, HIGH, f'Found after the label "{label}:" and converted to an ISO date.')


# ---------------------------------------------------------------- label fields


@dataclass(frozen=True)
class LabelField:
    name: str
    labels: tuple[str, ...]
    reader: Callable[[str, str], Reading]
    kind: str  # "text" | "name" | "identifier" | "country" | "date" (used to check corrections)


LABEL_FIELDS: list[LabelField] = [
    LabelField(
        "document_number",
        (
            "Invoice number",
            "Declaration number",
            "Certificate number",
            "BOM number",
            "Document number",
        ),
        read_text,
        "text",
    ),
    LabelField(
        "document_date", ("Invoice date", "Date of issue", "Issue date", "Date"), read_date, "date"
    ),
    LabelField("supplier_name", ("Seller", "Supplier", "Exporter"), read_name, "name"),
    LabelField("manufacturer_name", ("Manufacturer",), read_name, "name"),
    LabelField("ship_from_country", ("Ship from",), read_place_country, "country"),
    # Only an explicit site counts as manufacturing evidence; a "Manufacturer address"
    # may be a head office, so it is not read as the place of manufacture.
    LabelField("manufacturing_country", ("Manufacturing site",), read_place_country, "country"),
    LabelField("declared_origin", ("Country of origin",), read_country, "country"),
    LabelField(
        "part_number", ("Part number", "Product part number"), read_identifier, "identifier"
    ),
    LabelField("valid_from", ("Valid from",), read_date, "date"),
    LabelField("valid_to", ("Valid until", "Valid to"), read_date, "date"),
]

# Field name -> kind, including the BOM line (free text when corrected).
FIELD_KINDS: dict[str, str] = {f.name: f.kind for f in LABEL_FIELDS} | {"bom_line": "text"}


def _label_pattern(labels: tuple[str, ...]) -> re.Pattern[str]:
    # ^ and $ match at each line start/end (re.M). The label must be the whole start
    # of the line and be followed by ":", so "Seller address:" never matches "Seller".
    # The value is "the rest of the line"; spaces around it are trimmed in Python.
    # (A lazy "[^\n]*?" followed by optional spaces backtracks quadratically on long
    # lines, which a crafted PDF could use to stall the server: a ReDoS.)
    alternatives = "|".join(re.escape(label) for label in sorted(labels, key=len, reverse=True))
    return re.compile(
        rf"^[ \t]*(?P<label>{alternatives})[ \t]*:(?P<value>[^\n]*)$",
        re.MULTILINE | re.IGNORECASE,
    )


def _trimmed(match: re.Match[str], group: str) -> tuple[str, int, int]:
    """A group's text without surrounding spaces/tabs, and its span in the page text."""
    padded = match[group]
    start = match.start(group) + len(padded) - len(padded.lstrip(" \t"))
    text = padded.strip(" \t")
    return text, start, start + len(text)


LABEL_PATTERNS = [(spec, _label_pattern(spec.labels)) for spec in LABEL_FIELDS]

BOM_LINE = re.compile(
    r"^[ \t]*(?P<all>Line[ \t]+(?P<line>\d+)[ \t]*\|(?P<component>[^|\n]*)\|"
    r"[ \t]*Part[ \t]*(?P<part>[^|\n]*)\|[ \t]*Qty[ \t]*(?P<qty>[^|\n]*)\|"
    r"[ \t]*Origin:?(?P<origin>[^|\n]*))$",
    re.MULTILINE | re.IGNORECASE,
)
MISSING_MARKS = {"", "-", "n/a", "na", "?", "tbd"}


# ---------------------------------------------------------------- extraction


@dataclass(frozen=True)
class ExtractedField:
    field_name: str
    raw_value: str
    normalized_value: str | None
    page_number: int
    span_start: int
    span_end: int
    extractor: str
    confidence: Decimal
    confidence_reason: str
    details: dict[str, Any] | None = field(default=None)


def _part(value: str) -> str | None:
    text = clean_text(value)
    return None if text is None or text.lower() in MISSING_MARKS else text


def _bom_line(match: re.Match[str], page_number: int) -> ExtractedField:
    component, part, qty, origin_raw = (
        _part(match[name]) for name in ("component", "part", "qty", "origin")
    )
    origin = normalize_country(origin_raw) if origin_raw else None
    missing = [
        label
        for label, value in (("component", component), ("part", part), ("quantity", qty))
        if value is None
    ] + (["origin"] if origin_raw is None else [])
    details = {
        "line": int(match["line"]),
        "component": component,
        "part_number": part,
        "quantity": qty,
        "origin_raw": origin_raw,
        "origin": origin,
        "missing": missing,
    }
    if origin_raw is not None and origin is None:
        confidence = NOT_UNDERSTOOD
        reason = f'BOM line read, but origin "{origin_raw}" is not a country we know.'
    else:
        confidence = ASSUMED
        reason = "BOM line read by its column layout."
        if missing:
            reason += f" Not filled in: {', '.join(missing)}."
    summary = " · ".join([component or "?", part or "?", f"qty {qty or '?'}", origin or "origin ?"])
    raw, start, end = _trimmed(match, "all")
    return ExtractedField(
        field_name="bom_line",
        raw_value=raw,
        normalized_value=summary,
        page_number=page_number,
        span_start=start,
        span_end=end,
        extractor="bom_line",
        confidence=confidence,
        confidence_reason=reason,
        details=details,
    )


def extract_fields(pages: list[str]) -> list[ExtractedField]:
    """Find every known field on every page. pages[0] is page 1.

    The text is data: we only match patterns in it, nothing in it is followed.
    """
    found: list[ExtractedField] = []
    for page_number, text in enumerate(pages, start=1):
        for spec, pattern in LABEL_PATTERNS:
            for match in pattern.finditer(text):
                label = match["label"]
                raw, start, end = _trimmed(match, "value")
                if not raw:
                    continue  # a label with nothing after it
                reading = spec.reader(raw, label)
                found.append(
                    ExtractedField(
                        field_name=spec.name,
                        raw_value=raw,
                        normalized_value=reading.normalized,
                        page_number=page_number,
                        span_start=start,
                        span_end=end,
                        extractor=f"label:{label.lower()}",
                        confidence=reading.confidence,
                        confidence_reason=reading.reason,
                        details=reading.details,
                    )
                )
        found.extend(_bom_line(m, page_number) for m in BOM_LINE.finditer(text))
    found.sort(key=lambda f: (f.page_number, f.span_start))
    return found


# ---------------------------------------------------------------- reviewer corrections


class CorrectionError(ValueError):
    """A reviewer's corrected value does not fit the field. Message is safe to show."""


MAX_CORRECTION_CHARS = 500


def normalize_correction(field_name: str, value: str) -> str:
    """Check and normalise a value typed by a reviewer, using the field's kind.

    A corrected country must be a known country (stored as ISO code); a corrected
    date must be a clear date (stored as ISO). Names and part numbers get the same
    normalisation as extracted values, so both can be compared. Other text is kept.
    """
    text = clean_text(value)
    if text is None:
        raise CorrectionError("Enter a value.")
    if len(text) > MAX_CORRECTION_CHARS:
        raise CorrectionError(f"Keep the value under {MAX_CORRECTION_CHARS} characters.")
    kind = FIELD_KINDS.get(field_name, "text")
    if kind == "country":
        code = normalize_country(text)
        if code is None:
            raise CorrectionError("Enter a country name or a two-letter ISO code (e.g. CN).")
        return code
    if kind == "date":
        parsed = parse_date(text)
        if parsed is None or parsed.ambiguous:
            raise CorrectionError("Enter a clear date, for example 2026-08-03.")
        return parsed.value.isoformat()
    if kind == "identifier":
        return normalize_identifier(text)
    if kind == "name":
        return normalize_name(text) or text
    return text
