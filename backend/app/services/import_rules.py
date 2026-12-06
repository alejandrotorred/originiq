"""What each import kind expects, and pure row validation (no database).

Each row ends up either valid (with clean values) or invalid (with errors).
Warnings never block a row; they tell the analyst something was changed or looks odd.
Every issue carries the sheet and row number, so the analyst can find it in the file.
"""

import re
from dataclasses import dataclass
from typing import Any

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

    def add(self, severity: str, field: str, code: str, message: str, value: Any = None) -> None:
        self.issues.append(
            {
                "sheet": self.sheet,
                "row": self.row,
                "field": field,
                "column": self.mapping.get(field),
                "severity": severity,
                "code": code,
                "message": message,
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
            chk.add("error", field, "missing", "Country is required.")
        return None
    code = normalize_country(raw)
    if code is None:
        chk.add("error", field, "invalid_country", f"'{raw}' is not a known country.", raw)
    elif code != raw.upper():
        chk.add("warning", field, "country_converted", f"'{raw}' read as {code}.", raw)
    return code


def check_supplier_row(
    values: dict[str, Any], mapping: dict[str, str], chk: RowChecker
) -> dict[str, Any]:
    code = _get(values, mapping, "supplier_code")
    name = _get(values, mapping, "legal_name")
    if code is None:
        chk.add("error", "supplier_code", "missing", "Supplier code is required.")
    if name is None:
        chk.add("error", "legal_name", "missing", "Legal name is required.")

    hq_raw = _get(values, mapping, "hq_country")
    hq = _country(chk, "hq_country", hq_raw)
    if hq_raw is None:
        chk.add("warning", "hq_country", "missing", "HQ country is empty.")

    role_raw = _get(values, mapping, "role")
    role = "unknown"
    if role_raw:
        role = ROLE_WORDS.get(role_raw.lower(), "unknown")
        if role == "unknown":
            message = f"Role '{role_raw}' not recognised."
            chk.add("warning", "role", "unknown_role", message, role_raw)

    identifiers = []
    for field, scheme in (("vat_number", "VAT"), ("duns", "DUNS")):
        raw = _get(values, mapping, field)
        if raw:
            ident = normalize_identifier(raw)
            if scheme == "DUNS" and not (ident.isdigit() and len(ident) == 9):
                chk.add("warning", field, "duns_format", "DUNS should have 9 digits.", raw)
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
    }


def check_product_row(
    values: dict[str, Any], mapping: dict[str, str], chk: RowChecker
) -> dict[str, Any]:
    sku = _get(values, mapping, "sku")
    name = _get(values, mapping, "name")
    if sku is None:
        chk.add("error", "sku", "missing", "SKU is required.")
    if name is None:
        chk.add("error", "name", "missing", "Product name is required.")

    hs_raw = _get(values, mapping, "hs_code_declared")
    hs = None
    if hs_raw:
        hs = normalize_hs_code(hs_raw)
        if hs is None:
            message = "HS code must be 6-10 digits."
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
            chk.add("warning", "gtin", "gtin_check_digit", "GTIN check digit is wrong.", gtin)
        identifiers.append({"scheme": "GTIN", "value": gtin_clean})

    supplier_code = _get(values, mapping, "supplier_code")
    relation_raw = _get(values, mapping, "relation")
    relation = "sells"
    if relation_raw:
        relation = RELATION_WORDS.get(relation_raw.lower(), "")
        if not relation:
            message = "Use manufactures, sells or distributes."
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


def validate_rows(
    kind: str,
    sheet: str,
    rows: list[dict[str, Any]],
    mapping: dict[str, str],
    existing_keys: set[str] | None = None,
    known_supplier_codes: set[str] | None = None,
) -> dict[str, Any]:
    """Validate every row. Returns a report that is stored on the import batch as JSON.

    existing_keys: codes/SKUs already in the workspace (re-importing is an error in MVP).
    known_supplier_codes: for products, used to warn when the supplier is unknown.
    """
    existing_keys = existing_keys or set()
    key_field = KEY_FIELD[kind]
    seen: dict[str, int] = {}
    results = []
    for raw in rows:
        chk = RowChecker(sheet, raw["row"], mapping)
        clean = ROW_CHECKS[kind](raw["values"], mapping, chk)
        key = clean.get(key_field)
        if key and key in seen:
            chk.add("error", key_field, "duplicate", f"Same as row {seen[key]}.", key)
        elif key and key in existing_keys:
            message = "Already imported in this workspace."
            chk.add("error", key_field, "already_exists", message, key)
        if key and key not in seen:
            seen[key] = raw["row"]
        supplier_code = clean.get("supplier_code") if kind == "products" else None
        unknown_supplier = (
            supplier_code is not None
            and known_supplier_codes is not None
            and supplier_code not in known_supplier_codes
        )
        if unknown_supplier:
            message = "No supplier with this code; product is imported without a supplier link."
            chk.add("warning", "supplier_code", "unknown_supplier", message, supplier_code)
            clean["supplier_code"] = None
        results.append(
            {"row": raw["row"], "valid": not chk.has_errors, "clean": clean, "issues": chk.issues}
        )

    issues = [issue for r in results for issue in r["issues"]]
    return {
        "total_rows": len(results),
        "valid_rows": sum(r["valid"] for r in results),
        "invalid_rows": sum(not r["valid"] for r in results),
        "error_count": sum(i["severity"] == "error" for i in issues),
        "warning_count": sum(i["severity"] == "warning" for i in issues),
        "issues": issues,
        "rows": results,
    }
