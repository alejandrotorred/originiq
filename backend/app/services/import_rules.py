"""What each import kind expects, and pure row validation (no database).

Each row ends up either valid (with clean values) or invalid (with errors).
Warnings never block a row; they tell the analyst something was changed or looks odd.
Every issue carries the sheet and row number, so the analyst can find it in the file,
and a message (key + values, D-041) so the screen and the corrected file can show it in
English or Spanish.

Re-importing (D-044): a code / SKU that is already saved is not an error. The row is
"new", "update" (with each changed field, before -> after) or "same". Only mapped,
non-empty cells count: an empty cell never erases a saved value.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from app.i18n import Msg
from app.services.normalize import (
    clean_text,
    gtin_check_digit_ok,
    normalize_country,
    normalize_hs_code,
    normalize_identifier,
    normalize_name,
    split_list,
    strip_accents,
)


@dataclass(frozen=True)
class FieldSpec:
    name: str
    label: str
    required: bool = False
    synonyms: tuple[str, ...] = ()


SUPPLIER_FIELDS = (
    FieldSpec("supplier_code", "Supplier code", True, ("supplier id", "vendor id", "vendor code")),
    FieldSpec("legal_name", "Legal name", True, ("name", "supplier name", "company", "vendor")),
    FieldSpec("hq_country", "HQ country", False, ("country", "headquarters country", "hq")),
    FieldSpec("role", "Role", False, ("type", "supplier type", "business type")),
    FieldSpec("vat_number", "VAT number", False, ("vat", "vat id", "tax id")),
    FieldSpec("duns", "DUNS", False, ("duns number", "d-u-n-s")),
    FieldSpec(
        "aliases",
        "Other names (; separated)",
        False,
        ("alias", "aliases", "other names", "trading names", "aka"),
    ),
    FieldSpec("address_line", "Registered address", False, ("address", "street")),
    FieldSpec("city", "City", False, ("town",)),
    FieldSpec(
        "ship_from_country",
        "Ships from (country)",
        False,
        ("ship from", "ships from", "dispatch country"),
    ),
)

PRODUCT_FIELDS = (
    FieldSpec("sku", "SKU", True, ("item", "item code", "article", "part number", "our part no")),
    FieldSpec("name", "Product name", True, ("product", "item name", "title")),
    FieldSpec("description", "Description", False, ("details", "long description")),
    FieldSpec("mpn", "Manufacturer part number", False, ("mpn", "mfr part no", "manufacturer pn")),
    FieldSpec("gtin", "GTIN / EAN", False, ("ean", "barcode", "upc")),
    FieldSpec("hs_code_declared", "HS code (declared)", False, ("hs code", "hs", "tariff code")),
    FieldSpec(
        "origin_country_recorded",
        "Country of origin (as recorded)",
        False,
        ("country of origin", "coo", "origin country", "origin"),
    ),
    FieldSpec("supplier_code", "Supplier code", False, ("supplier id", "vendor id", "vendor code")),
    FieldSpec("relation", "Supplier relation", False, ("relationship",)),
)

FIELDS_BY_KIND: dict[str, tuple[FieldSpec, ...]] = {
    "suppliers": SUPPLIER_FIELDS,
    "products": PRODUCT_FIELDS,
}

ROLE_WORDS = {
    "manufacturer": "manufacturer",
    "maker": "manufacturer",
    "factory": "manufacturer",
    "producer": "manufacturer",
    "trader": "trader",
    "trading company": "trader",
    "trading": "trader",
    "broker": "trader",
    "distributor": "distributor",
    "wholesaler": "distributor",
    "reseller": "distributor",
}

RELATION_WORDS = {"manufactures": "manufactures", "sells": "sells", "distributes": "distributes"}


def _header_key(value: str) -> str:
    """ "Legal Name " / "legal_name" / "LEGAL-NAME" -> "legalname" """
    return re.sub(r"[^a-z0-9]", "", strip_accents(value).lower())


def suggest_mapping(kind: str, columns: list[str]) -> dict[str, str]:
    """Guess which file column feeds which field, by name. The user can change it."""
    by_key = {_header_key(col): col for col in columns}
    mapping: dict[str, str] = {}
    for spec in FIELDS_BY_KIND[kind]:
        for candidate in (spec.name, spec.label, *spec.synonyms):
            column = by_key.get(_header_key(candidate))
            if column and column not in mapping.values():
                mapping[spec.name] = column
                break
    return mapping


def mapping_problems(kind: str, mapping: dict[str, str], columns: list[str]) -> list[str]:
    """Problems that stop validation entirely (not row-level)."""
    known = {spec.name for spec in FIELDS_BY_KIND[kind]}
    problems = [f"Unknown field '{f}'." for f in mapping if f not in known]
    problems += [f"Column '{c}' is not in the file." for c in mapping.values() if c not in columns]
    problems += [
        f"Required field '{spec.label}' is not mapped."
        for spec in FIELDS_BY_KIND[kind]
        if spec.required and spec.name not in mapping
    ]
    if len(set(mapping.values())) != len(mapping):
        problems.append("The same column is mapped to more than one field.")
    return problems


class RowChecker:
    """Collects issues for one row."""

    def __init__(self, sheet: str, row: int, mapping: dict[str, str]):
        self.sheet, self.row, self.mapping = sheet, row, mapping
        self.issues: list[dict[str, Any]] = []

    def add(self, severity: str, field: str, code: str, message: Msg, value: Any = None) -> None:
        self.issues.append(
            {
                "sheet": self.sheet,
                "row": self.row,
                "field": field,
                "column": self.mapping.get(field),
                "severity": severity,
                "code": code,
                "message": str(message),
                "msg": message.to_json(),
                "value": value,
            }
        )

    @property
    def has_errors(self) -> bool:
        return any(i["severity"] == "error" for i in self.issues)


def _get(values: dict[str, Any], mapping: dict[str, str], field: str) -> str | None:
    column = mapping.get(field)
    return clean_text(values.get(column)) if column else None


def _country(chk: RowChecker, field: str, raw: str | None, required: bool = False) -> str | None:
    if raw is None:
        if required:
            chk.add("error", field, "missing", Msg("imp.missing.country"))
        return None
    code = normalize_country(raw)
    if code is None:
        chk.add("error", field, "invalid_country", Msg("imp.invalid_country", raw=raw), raw)
    elif code != raw.upper():
        msg = Msg("imp.country_converted", raw=raw, code=code)
        chk.add("warning", field, "country_converted", msg, raw)
    return code


def check_supplier_row(
    values: dict[str, Any], mapping: dict[str, str], chk: RowChecker
) -> dict[str, Any]:
    code = _get(values, mapping, "supplier_code")
    name = _get(values, mapping, "legal_name")
    if code is None:
        chk.add("error", "supplier_code", "missing", Msg("imp.missing.supplier_code"))
    if name is None:
        chk.add("error", "legal_name", "missing", Msg("imp.missing.legal_name"))

    hq_raw = _get(values, mapping, "hq_country")
    hq = _country(chk, "hq_country", hq_raw)
    if hq_raw is None:
        chk.add("warning", "hq_country", "missing", Msg("imp.missing.hq_country"))

    role_raw = _get(values, mapping, "role")
    role = "unknown"
    if role_raw:
        role = ROLE_WORDS.get(role_raw.lower(), "unknown")
        if role == "unknown":
            message = Msg("imp.unknown_role", raw=role_raw)
            chk.add("warning", "role", "unknown_role", message, role_raw)

    identifiers = []
    for field, scheme in (("vat_number", "VAT"), ("duns", "DUNS")):
        raw = _get(values, mapping, field)
        if raw:
            ident = normalize_identifier(raw)
            if scheme == "DUNS" and not (ident.isdigit() and len(ident) == 9):
                chk.add("warning", field, "duns_format", Msg("imp.duns_format"), raw)
            identifiers.append({"scheme": scheme, "value": ident})

    addresses = []
    line, city = _get(values, mapping, "address_line"), _get(values, mapping, "city")
    if hq and (line or city):
        addresses.append({"type": "registered", "line": line, "city": city, "country": hq})
    ship_from = _country(chk, "ship_from_country", _get(values, mapping, "ship_from_country"))
    if ship_from:
        addresses.append({"type": "ship_from", "line": None, "city": None, "country": ship_from})

    return {
        "supplier_code": code.upper() if code else None,
        "legal_name": name,
        "normalized_name": normalize_name(name) if name else None,
        "hq_country": hq,
        "role": role,
        "identifiers": identifiers,
        "aliases": split_list(_get(values, mapping, "aliases")),
        "addresses": addresses,
        # Flat copies, so a re-import can compare field by field (D-044).
        "address_line": line,
        "city": city,
        "ship_from_country": ship_from,
    }


def check_product_row(
    values: dict[str, Any], mapping: dict[str, str], chk: RowChecker
) -> dict[str, Any]:
    sku = _get(values, mapping, "sku")
    name = _get(values, mapping, "name")
    if sku is None:
        chk.add("error", "sku", "missing", Msg("imp.missing.sku"))
    if name is None:
        chk.add("error", "name", "missing", Msg("imp.missing.name"))

    hs_raw = _get(values, mapping, "hs_code_declared")
    hs = None
    if hs_raw:
        hs = normalize_hs_code(hs_raw)
        if hs is None:
            message = Msg("imp.invalid_hs")
            chk.add("error", "hs_code_declared", "invalid_hs", message, hs_raw)

    origin = _country(
        chk, "origin_country_recorded", _get(values, mapping, "origin_country_recorded")
    )

    identifiers = []
    mpn = _get(values, mapping, "mpn")
    if mpn:
        identifiers.append({"scheme": "MPN", "value": normalize_identifier(mpn)})
    gtin = _get(values, mapping, "gtin")
    if gtin:
        gtin_clean = normalize_identifier(gtin)
        if not gtin_check_digit_ok(gtin_clean):
            chk.add("warning", "gtin", "gtin_check_digit", Msg("imp.gtin_check_digit"), gtin)
        identifiers.append({"scheme": "GTIN", "value": gtin_clean})

    supplier_code = _get(values, mapping, "supplier_code")
    relation_raw = _get(values, mapping, "relation")
    relation = "sells"
    if relation_raw:
        relation = RELATION_WORDS.get(relation_raw.lower(), "")
        if not relation:
            message = Msg("imp.invalid_relation")
            chk.add("error", "relation", "invalid_relation", message, relation_raw)

    return {
        "sku": sku.upper() if sku else None,
        "name": name,
        "description": _get(values, mapping, "description"),
        "hs_code_declared": hs,
        "origin_country_recorded": origin,
        "identifiers": identifiers,
        "supplier_code": supplier_code.upper() if supplier_code else None,
        "relation": relation,
    }


ROW_CHECKS = {"suppliers": check_supplier_row, "products": check_product_row}
KEY_FIELD = {"suppliers": "supplier_code", "products": "sku"}


def comparable(kind: str, clean: dict[str, Any]) -> dict[str, Any]:
    """The values a file can state, by field name, in one plain form, so a saved record
    and a file row can be compared field by field. Lists become sorted "a; b" text."""
    idents = {i["scheme"]: i["value"] for i in clean.get("identifiers", [])}
    if kind == "suppliers":
        aliases = sorted(clean.get("aliases") or [])
        return {
            "legal_name": clean.get("legal_name"),
            "hq_country": clean.get("hq_country"),
            "role": clean.get("role"),
            "vat_number": idents.get("VAT"),
            "duns": idents.get("DUNS"),
            "aliases": "; ".join(aliases) if aliases else None,
            "address_line": clean.get("address_line"),
            "city": clean.get("city"),
            "ship_from_country": clean.get("ship_from_country"),
        }
    return {
        "name": clean.get("name"),
        "description": clean.get("description"),
        "hs_code_declared": clean.get("hs_code_declared"),
        "origin_country_recorded": clean.get("origin_country_recorded"),
        "mpn": idents.get("MPN"),
        "gtin": idents.get("GTIN"),
        "supplier_code": clean.get("supplier_code"),
        "relation": clean.get("relation"),
    }


def changed_fields(
    kind: str,
    values: dict[str, Any],
    mapping: dict[str, str],
    clean: dict[str, Any],
    current: Mapping[str, Any],
) -> list[dict[str, Any]]:
    """Fields where the file row says something different from the saved record.

    Only mapped columns with a value count (an empty cell never erases). A value the
    checks could not use (an unknown role, an unknown supplier code) is not a change.
    """
    new = comparable(kind, clean)
    changes = []
    for field, column in mapping.items():
        if field == KEY_FIELD[kind] or field not in new:
            continue
        if clean_text(values.get(column)) is None:
            continue  # empty cell: keep what is saved
        after = new[field]
        if after is None or (field == "role" and after == "unknown"):
            continue
        before = current.get(field)
        if field == "relation" and not (current.get("supplier_code") or new["supplier_code"]):
            continue  # no supplier link saved or given: a relation word has nothing to describe
        if after != before:
            changes.append({"field": field, "column": column, "before": before, "after": after})
    return changes


def validate_rows(
    kind: str,
    sheet: str,
    rows: list[dict[str, Any]],
    mapping: dict[str, str],
    existing: Mapping[str, Mapping[str, Any]] | None = None,
    known_supplier_codes: set[str] | None = None,
) -> dict[str, Any]:
    """Validate every row. Returns a report that is stored on the import batch as JSON.

    existing: saved records by code / SKU, each as comparable() values. A row with a
    saved code is an update (if something changed) or unchanged, never an error.
    known_supplier_codes: for products, used to warn when the supplier is unknown.
    """
    existing = existing or {}
    key_field = KEY_FIELD[kind]
    seen: dict[str, int] = {}
    results = []
    for raw in rows:
        chk = RowChecker(sheet, raw["row"], mapping)
        clean = ROW_CHECKS[kind](raw["values"], mapping, chk)
        key = clean.get(key_field)
        if key and key in seen:
            message = Msg("imp.duplicate", row=seen[key])
            chk.add("error", key_field, "duplicate", message, key)
        if key and key not in seen:
            seen[key] = raw["row"]
        supplier_code = clean.get("supplier_code") if kind == "products" else None
        unknown_supplier = (
            supplier_code is not None
            and known_supplier_codes is not None
            and supplier_code not in known_supplier_codes
        )
        if unknown_supplier:
            message = Msg("imp.unknown_supplier")
            chk.add("warning", "supplier_code", "unknown_supplier", message, supplier_code)
            clean["supplier_code"] = None
        valid = not chk.has_errors
        action, changes = None, []
        if valid:
            if key in existing:
                changes = changed_fields(kind, raw["values"], mapping, clean, existing[key])
                action = "update" if changes else "same"
            else:
                action = "new"
        results.append(
            {
                "row": raw["row"],
                "valid": valid,
                "action": action,
                "changes": changes,
                "clean": clean,
                "issues": chk.issues,
            }
        )

    issues = [issue for r in results for issue in r["issues"]]
    return {
        "kind": kind,
        "total_rows": len(results),
        "valid_rows": sum(r["valid"] for r in results),
        "invalid_rows": sum(not r["valid"] for r in results),
        "new_rows": sum(r["action"] == "new" for r in results),
        "updated_rows": sum(r["action"] == "update" for r in results),
        "unchanged_rows": sum(r["action"] == "same" for r in results),
        # Saved before but not in this file. Listed only: nothing is deleted.
        "not_in_file": sorted(set(existing) - set(seen)),
        "error_count": sum(i["severity"] == "error" for i in issues),
        "warning_count": sum(i["severity"] == "warning" for i in issues),
        "issues": issues,
        "rows": results,
    }
