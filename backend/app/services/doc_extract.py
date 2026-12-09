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
from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal
from typing import Any

from app.i18n import Msg
from app.services.normalize import (
    EU,
    clean_text,
    is_eu,
    normalize_country,
    normalize_identifier,
    normalize_name,
    normalize_origin_kind,
)

EXTRACTOR_VERSION = "doc-rules-3"  # bump when patterns or scoring change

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
    reason: Msg  # shown to the reviewer; a message so it can be shown in Spanish (D-041)
    details: dict[str, Any] | None = None


def read_text(raw: str, label: str) -> Reading:
    return Reading(clean_text(raw), HIGH, Msg("ext.after_label", label=label))


def read_name(raw: str, label: str) -> Reading:
    key = normalize_name(raw)
    if not key:
        return Reading(None, NOT_UNDERSTOOD, Msg("ext.no_name", label=label))
    return Reading(key, HIGH, Msg("ext.name", label=label))


def read_identifier(raw: str, label: str) -> Reading:
    return Reading(normalize_identifier(raw), HIGH, Msg("ext.identifier", label=label))


def read_country(raw: str, label: str) -> Reading:
    code = normalize_country(raw)
    if code is None:
        return Reading(None, NOT_UNDERSTOOD, Msg("ext.country_unknown", raw=raw, label=label))
    return Reading(code, HIGH, Msg("ext.country", label=label))


# Labels that say which kind of origin the line states (D-048).
ORIGIN_LINE_KINDS = {
    "preferential origin": "preferential",
    "non-preferential origin": "non_preferential",
}


def read_declared_origin(raw: str, label: str) -> Reading:
    """A declared origin. The label may say its kind ("Preferential origin: EU").

    "EU" is accepted only on a preferential line here; on other lines it waits for
    the document's "Origin type" (see _settle_eu) and is otherwise left for review.
    """
    kind = ORIGIN_LINE_KINDS.get(label.lower())
    details = {"origin_kind": kind} if kind else None
    if is_eu(raw):
        if kind == "preferential":
            return Reading(EU, HIGH, Msg("ext.eu_preferential", label=label), details)
        return Reading(None, NOT_UNDERSTOOD, Msg("ext.eu_not_preferential", label=label), details)
    reading = read_country(raw, label)
    return Reading(reading.normalized, reading.confidence, reading.reason, details)


def read_origin_kind(raw: str, label: str) -> Reading:
    kind = normalize_origin_kind(raw)
    if kind is None:
        return Reading(None, NOT_UNDERSTOOD, Msg("ext.origin_kind_unknown", raw=raw, label=label))
    return Reading(kind, HIGH, Msg("ext.origin_kind", label=label))


def read_place_country(raw: str, label: str) -> Reading:
    """ "Rotterdam, Netherlands" -> NL (the country is the last comma-separated part)."""
    last = raw.rsplit(",", 1)[-1]
    code = normalize_country(last)
    if code is None:
        return Reading(None, NOT_UNDERSTOOD, Msg("ext.place_unknown", raw=raw, label=label))
    if "," not in raw:
        return Reading(code, HIGH, Msg("ext.country", label=label))
    return Reading(code, ASSUMED, Msg("ext.place_last", label=label))


def read_date(raw: str, label: str) -> Reading:
    parsed = parse_date(raw)
    if parsed is None:
        return Reading(None, NOT_UNDERSTOOD, Msg("ext.date_unknown", raw=raw, label=label))
    iso = parsed.value.isoformat()
    if parsed.ambiguous:
        return Reading(iso, AMBIGUOUS, Msg("ext.date_ambiguous", raw=raw, iso=iso))
    return Reading(iso, HIGH, Msg("ext.date", label=label))


# ---------------------------------------------------------------- label fields


@dataclass(frozen=True)
class LabelField:
    name: str
    labels: tuple[str, ...]
    reader: Callable[[str, str], Reading]
    # "text" | "name" | "identifier" | "country" | "date" | "origin_kind" (checks corrections)
    kind: str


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
    LabelField(
        "declared_origin",
        ("Country of origin", "Preferential origin", "Non-preferential origin"),
        read_declared_origin,
        "country",
    ),
    # Which kind of origin the document's statements are about, and under which
    # agreement (D-048). Only printed words count; nothing is guessed from the title.
    LabelField("origin_kind", ("Origin type", "Type of origin"), read_origin_kind, "origin_kind"),
    LabelField(
        "preference_agreement",
        ("Preferential agreement", "Trade agreement", "Agreement"),
        read_text,
        "text",
    ),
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
    confidence_reason: Msg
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
        reason = Msg("ext.bom_origin_unknown", origin=origin_raw)
    else:
        confidence = ASSUMED
        gaps = Msg("ext.bom_missing", fields=[Msg(f"bom.field.{m}") for m in missing])
        reason = Msg("ext.bom", missing=gaps if missing else "")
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
    return _settle_eu(found)


def _settle_eu(found: list[ExtractedField]) -> list[ExtractedField]:
    """Accept "Country of origin: EU" when the document says its origin is preferential.

    "EU" is not a country, so it is only a valid origin in a preferential statement.
    A line without its own kind takes the kind printed on the document ("Origin type").
    """
    kinds = {f.normalized_value for f in found if f.field_name == "origin_kind"}
    if kinds != {"preferential"}:
        return found  # not stated, not understood, or both kinds: a person decides
    settled = []
    for f in found:
        line_kind = (f.details or {}).get("origin_kind")
        if f.field_name == "declared_origin" and line_kind is None and is_eu(f.raw_value):
            label = f.extractor.removeprefix("label:").capitalize()
            f = replace(
                f,
                normalized_value=EU,
                confidence=HIGH,
                confidence_reason=Msg("ext.eu_document_preferential", label=label),
            )
        settled.append(f)
    return settled


# ---------------------------------------------------------------- reviewer corrections


class CorrectionError(ValueError):
    """A reviewer's corrected value does not fit the field. Message is safe to show."""


MAX_CORRECTION_CHARS = 500


def normalize_correction(field_name: str, value: str, preferential: bool = False) -> str:
    """Check and normalise a value typed by a reviewer, using the field's kind.

    A corrected country must be a known country (stored as ISO code); "EU" only when
    the statement is preferential (D-048). A corrected date must be a clear date
    (stored as ISO). Names and part numbers get the same normalisation as extracted
    values, so both can be compared. Other text is kept.
    """
    text = clean_text(value)
    if text is None:
        raise CorrectionError("Enter a value.")
    if len(text) > MAX_CORRECTION_CHARS:
        raise CorrectionError(f"Keep the value under {MAX_CORRECTION_CHARS} characters.")
    kind = FIELD_KINDS.get(field_name, "text")
    if kind == "country" and field_name == "declared_origin" and is_eu(text):
        if not preferential:
            raise CorrectionError("EU is only valid for preferential origin. Enter one country.")
        return EU
    if kind == "origin_kind":
        origin_kind = normalize_origin_kind(text)
        if origin_kind is None:
            raise CorrectionError("Enter preferential or non-preferential.")
        return origin_kind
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
