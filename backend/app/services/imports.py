"""Import workflow: upload -> mapping + validation -> commit.

1. create_import: parse the file, store its rows on an import_batch, suggest a mapping.
2. apply_mapping: validate every row with that mapping; store the report.
3. commit_import: write the valid rows. Each row gets a source_record (file, sheet, row)
   and every supplier/product/alias/identifier points back to it (provenance).

Re-importing the same file after fixing it in Excel is normal (D-044): rows whose code /
SKU is already saved update only the fields that changed, each with an audit entry.
Nothing is deleted because a row is missing from the file.
"""

import hashlib
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.db.models import (
    AuditLog,
    ImportBatch,
    Product,
    ProductIdentifier,
    SourceRecord,
    Supplier,
    SupplierAddress,
    SupplierAlias,
    SupplierIdentifier,
    SupplierProductRelationship,
)
from app.i18n import render
from app.services.excel_roundtrip import (
    CorrectionProblem,
    build_corrected_copy,
    check_size,
    plan_marks,
)
from app.services.import_rules import (
    KEY_FIELD,
    comparable,
    mapping_problems,
    suggest_mapping,
    validate_rows,
)
from app.services.normalize import normalize_identifier, normalize_name
from app.services.spreadsheet import parse_spreadsheet

PREVIEW_ROWS = 10


class ImportProblem(ValueError):
    """A problem the user can fix (shown as a 4xx). `code` is machine-readable."""

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None):
        super().__init__(message)
        self.code, self.details = code, details or {}


def create_import(
    session: Session,
    workspace_id: uuid.UUID,
    kind: str,
    file_name: str,
    data: bytes,
    sheet: str | None = None,
) -> ImportBatch:
    parsed = parse_spreadsheet(file_name, data, sheet)  # raises SpreadsheetError
    batch = ImportBatch(
        workspace_id=workspace_id,
        kind=kind,
        status="uploaded",
        file_name=file_name[:255],
        sha256=hashlib.sha256(data).hexdigest(),
        sheet_name=parsed.sheet_name,
        columns=parsed.columns,
        raw_rows=parsed.rows,
        original_file=data,  # kept for the corrected copy (D-044)
        mapping=suggest_mapping(kind, parsed.columns),
    )
    session.add(batch)
    session.commit()
    return batch


def preview_rows(batch: ImportBatch) -> list[dict[str, Any]]:
    return batch.raw_rows[:PREVIEW_ROWS]


MAX_CHANGES_SHOWN = 500


def report_for_screen(report: dict[str, Any], kind: str, locale: str) -> dict[str, Any]:
    """The validation report as the screen needs it: issue messages in the asked
    language, and one line per changed field (capped) instead of the full rows."""
    issues = [
        {**i, "message": render(i["msg"], locale)} if i.get("msg") else i for i in report["issues"]
    ]
    changes = []
    for result in report["rows"]:
        if result.get("action") != "update":
            continue
        code = result["clean"].get(KEY_FIELD[kind])
        for change in result["changes"]:
            changes.append({"row": result["row"], "code": code, **change})
    return {
        **{k: v for k, v in report.items() if k != "rows"},
        "issues": issues,
        "changes": changes[:MAX_CHANGES_SHOWN],
    }


def corrected_copy(batch: ImportBatch, locale: str) -> tuple[bytes, str]:
    """The person's own file with OriginIQ's changes and notes (D-044)."""
    if batch.status not in ("validated", "committed") or not batch.validation_report:
        raise ImportProblem("not_checked_yet", "Check the column mapping first.")
    if batch.original_file is None:
        message = "This import has no stored file. Upload the file again."
        raise ImportProblem("no_original_file", message)
    try:
        check_size(len(batch.raw_rows), len(batch.columns))
        marks = plan_marks(
            batch.kind, batch.mapping or {}, batch.raw_rows, batch.validation_report, locale
        )
        return build_corrected_copy(
            file_name=batch.file_name,
            data=batch.original_file,
            sheet_name=batch.sheet_name,
            columns=batch.columns,
            marks=marks,
            locale=locale,
        )
    except CorrectionProblem as exc:
        raise ImportProblem(exc.code, str(exc)) from exc


def apply_mapping(session: Session, batch: ImportBatch, mapping: dict[str, str]) -> ImportBatch:
    if batch.status == "committed":
        raise ImportProblem("already_committed", "This import was already committed.")
    problems = mapping_problems(batch.kind, mapping, batch.columns)
    if problems:
        raise ImportProblem(
            "invalid_mapping", "The column mapping is not valid.", {"problems": problems}
        )

    if batch.kind == "suppliers":
        existing = {
            s.supplier_code: supplier_values(s)
            for s in _saved_suppliers(session, batch.workspace_id)
        }
        known_suppliers = None
    else:
        existing = {p.sku: product_values(p) for p in _saved_products(session, batch.workspace_id)}
        known_suppliers = _existing(session, Supplier.supplier_code, Supplier.workspace_id, batch)

    batch.mapping = mapping
    batch.validation_report = validate_rows(
        batch.kind,
        batch.sheet_name or "",
        batch.raw_rows,
        mapping,
        existing=existing,
        known_supplier_codes=known_suppliers,
    )
    batch.status = "validated"
    session.commit()
    return batch


def _existing(session: Session, column, workspace_column, batch: ImportBatch) -> set[str]:
    return set(session.scalars(select(column).where(workspace_column == batch.workspace_id)))


def _saved_suppliers(session: Session, workspace_id: uuid.UUID) -> list[Supplier]:
    query = (
        select(Supplier)
        .where(Supplier.workspace_id == workspace_id)
        .options(
            selectinload(Supplier.identifiers),
            selectinload(Supplier.aliases),
            selectinload(Supplier.addresses),
        )
    )
    return list(session.scalars(query))


def _saved_products(session: Session, workspace_id: uuid.UUID) -> list[Product]:
    query = (
        select(Product)
        .where(Product.workspace_id == workspace_id)
        .options(
            selectinload(Product.identifiers),
            selectinload(Product.supplier_links).selectinload(SupplierProductRelationship.supplier),
        )
    )
    return list(session.scalars(query))


def _address(supplier: Supplier, kind: str) -> SupplierAddress | None:
    return next((a for a in supplier.addresses if a.type == kind), None)


def supplier_values(supplier: Supplier) -> dict[str, Any]:
    """A saved supplier in the same plain form as a file row (import_rules.comparable)."""
    registered, ship_from = _address(supplier, "registered"), _address(supplier, "ship_from")
    return comparable(
        "suppliers",
        {
            "legal_name": supplier.legal_name,
            "hq_country": supplier.hq_country,
            "role": supplier.role,
            "identifiers": [
                {"scheme": i.scheme, "value": i.value}
                for i in supplier.identifiers
                if i.scheme in ("VAT", "DUNS")
            ],
            "aliases": [a.alias for a in supplier.aliases],
            "address_line": registered.line if registered else None,
            "city": registered.city if registered else None,
            "ship_from_country": ship_from.country if ship_from else None,
        },
    )


def product_values(product: Product) -> dict[str, Any]:
    link = product.supplier_links[0] if product.supplier_links else None
    return comparable(
        "products",
        {
            "name": product.name,
            "description": product.description,
            "hs_code_declared": product.hs_code_declared,
            "origin_country_recorded": product.origin_country_recorded,
            "identifiers": [
                {"scheme": i.scheme, "value": i.value}
                for i in product.identifiers
                if i.scheme in ("MPN", "GTIN")
            ],
            "supplier_code": link.supplier.supplier_code if link else None,
            "relation": link.relation if link else None,
        },
    )


def commit_import(session: Session, batch: ImportBatch, actor: str) -> dict[str, int]:
    if batch.status == "committed":
        raise ImportProblem("already_committed", "This import was already committed.")
    if batch.status != "validated" or not batch.validation_report:
        raise ImportProblem("not_validated", "Submit a column mapping before committing.")

    raw_by_row = {r["row"]: r["values"] for r in batch.raw_rows}
    created = updated = unchanged = skipped = 0
    for result in batch.validation_report["rows"]:
        if not result["valid"]:
            skipped += 1
            continue
        # Reports saved before D-044 have no "action": every valid row was new.
        action = result.get("action") or "new"
        if action == "same":
            unchanged += 1
            continue
        source = SourceRecord(
            workspace_id=batch.workspace_id,
            kind="spreadsheet_row",
            import_batch_id=batch.id,
            locator={"file": batch.file_name, "sheet": batch.sheet_name, "row": result["row"]},
            raw=raw_by_row[result["row"]],
        )
        session.add(source)
        session.flush()  # gives source.id
        if action == "update":
            _update_record(session, batch, result, source.id, actor)
            updated += 1
        elif batch.kind == "suppliers":
            _write_supplier(session, batch.workspace_id, result["clean"], source.id)
            created += 1
        else:
            _write_product(session, batch.workspace_id, result["clean"], source.id)
            created += 1

    batch.status = "committed"
    batch.committed_at = datetime.now(UTC)
    summary = {"created": created, "updated": updated, "unchanged": unchanged, "skipped": skipped}
    session.add(
        AuditLog(
            workspace_id=batch.workspace_id,
            actor=actor,
            action="import.commit",
            entity_type="import_batch",
            entity_id=batch.id,
            after={"kind": batch.kind, "file_name": batch.file_name, **summary},
        )
    )
    try:
        session.commit()  # one transaction: all rows or none
    except IntegrityError as exc:
        # Someone imported the same code/SKU after this batch was validated.
        session.rollback()
        raise ImportProblem(
            "conflict", "Data changed since validation. Submit the mapping again."
        ) from exc
    return summary


def _update_record(
    session: Session,
    batch: ImportBatch,
    result: dict[str, Any],
    source_id: uuid.UUID,
    actor: str,
) -> None:
    """Apply only the changed fields of one row to the saved record (D-044)."""
    clean, changes = result["clean"], result["changes"]
    fields = {c["field"] for c in changes}
    if batch.kind == "suppliers":
        record: Supplier | Product | None = session.scalar(
            select(Supplier).where(
                Supplier.workspace_id == batch.workspace_id,
                Supplier.supplier_code == clean["supplier_code"],
            )
        )
        if record is None:  # deleted since validation (not possible from the app today)
            raise ImportProblem(
                "conflict", "Data changed since validation. Submit the mapping again."
            )
        _apply_supplier_changes(record, clean, fields, source_id)
        entity_type, label = "supplier", record.supplier_code
    else:
        record = session.scalar(
            select(Product).where(
                Product.workspace_id == batch.workspace_id, Product.sku == clean["sku"]
            )
        )
        if record is None:
            raise ImportProblem(
                "conflict", "Data changed since validation. Submit the mapping again."
            )
        _apply_product_changes(session, record, clean, fields, source_id)
        entity_type, label = "product", record.sku
    record.source_record_id = source_id  # newest row this record came from
    session.add(
        AuditLog(
            workspace_id=batch.workspace_id,
            actor=actor,
            action=f"{entity_type}.update_from_import",
            entity_type=entity_type,
            entity_id=record.id,
            before={"code": label, **{c["field"]: c["before"] for c in changes}},
            after={
                "code": label,
                "file_name": batch.file_name,
                "row": result["row"],
                **{c["field"]: c["after"] for c in changes},
            },
        )
    )


def _replace_identifier(owner, cls, scheme: str, value: str | None, source_id) -> None:
    owner.identifiers[:] = [i for i in owner.identifiers if i.scheme != scheme]
    if value:
        owner.identifiers.append(cls(scheme=scheme, value=value, source_record_id=source_id))


def _apply_supplier_changes(
    supplier: Supplier, clean: dict[str, Any], fields: set[str], source_id: uuid.UUID
) -> None:
    if "legal_name" in fields:
        supplier.legal_name = clean["legal_name"]
        supplier.normalized_name = clean["normalized_name"]
    if "hq_country" in fields:
        supplier.hq_country = clean["hq_country"]
    if "role" in fields:
        supplier.role = clean["role"]
    idents = {i["scheme"]: i["value"] for i in clean["identifiers"]}
    for field, scheme in (("vat_number", "VAT"), ("duns", "DUNS")):
        if field in fields:
            _replace_identifier(supplier, SupplierIdentifier, scheme, idents.get(scheme), source_id)
    if "aliases" in fields:
        supplier.aliases[:] = [
            SupplierAlias(alias=a, normalized_alias=normalize_name(a), source_record_id=source_id)
            for a in clean["aliases"]
        ]
    if fields & {"hq_country", "address_line", "city"}:
        # The registered address is built from HQ country + street + city, as on import.
        old = _address(supplier, "registered")
        line = clean["address_line"] if "address_line" in fields else (old.line if old else None)
        city = clean["city"] if "city" in fields else (old.city if old else None)
        supplier.addresses[:] = [a for a in supplier.addresses if a.type != "registered"]
        if supplier.hq_country and (line or city):
            supplier.addresses.append(
                SupplierAddress(
                    type="registered",
                    line=line,
                    city=city,
                    country=supplier.hq_country,
                    source_record_id=source_id,
                )
            )
    if "ship_from_country" in fields:
        supplier.addresses[:] = [a for a in supplier.addresses if a.type != "ship_from"]
        supplier.addresses.append(
            SupplierAddress(
                type="ship_from",
                line=None,
                city=None,
                country=clean["ship_from_country"],
                source_record_id=source_id,
            )
        )


def _apply_product_changes(
    session: Session,
    product: Product,
    clean: dict[str, Any],
    fields: set[str],
    source_id: uuid.UUID,
) -> None:
    for field in ("name", "description", "hs_code_declared", "origin_country_recorded"):
        if field in fields:
            setattr(product, field, clean[field])
    idents = {i["scheme"]: i["value"] for i in clean["identifiers"]}
    for field, scheme in (("mpn", "MPN"), ("gtin", "GTIN")):
        if field in fields:
            _replace_identifier(product, ProductIdentifier, scheme, idents.get(scheme), source_id)
    if "supplier_code" in fields:
        supplier_id = session.scalar(
            select(Supplier.id).where(
                Supplier.workspace_id == product.workspace_id,
                Supplier.supplier_code == clean["supplier_code"],
            )
        )
        relation = clean["relation"]
        if "relation" not in fields and product.supplier_links:
            relation = product.supplier_links[0].relation  # relation column empty: keep it
        product.supplier_links[:] = []
        if supplier_id:
            product.supplier_links.append(
                SupplierProductRelationship(
                    supplier_id=supplier_id, relation=relation, source_record_id=source_id
                )
            )
    elif "relation" in fields:
        for link in product.supplier_links:
            link.relation = clean["relation"]


def _write_supplier(
    session: Session, workspace_id: uuid.UUID, clean: dict[str, Any], source_id: uuid.UUID
) -> None:
    supplier = Supplier(
        workspace_id=workspace_id,
        supplier_code=clean["supplier_code"],
        legal_name=clean["legal_name"],
        normalized_name=clean["normalized_name"],
        hq_country=clean["hq_country"],
        role=clean["role"],
        source_record_id=source_id,
    )
    supplier.identifiers.append(
        SupplierIdentifier(
            scheme="internal",
            value=normalize_identifier(clean["supplier_code"]),
            source_record_id=source_id,
        )
    )
    for ident in clean["identifiers"]:
        supplier.identifiers.append(SupplierIdentifier(**ident, source_record_id=source_id))
    for alias in clean["aliases"]:
        supplier.aliases.append(
            SupplierAlias(
                alias=alias, normalized_alias=normalize_name(alias), source_record_id=source_id
            )
        )
    for address in clean["addresses"]:
        supplier.addresses.append(SupplierAddress(**address, source_record_id=source_id))
    session.add(supplier)


def _write_product(
    session: Session, workspace_id: uuid.UUID, clean: dict[str, Any], source_id: uuid.UUID
) -> None:
    product = Product(
        workspace_id=workspace_id,
        sku=clean["sku"],
        name=clean["name"],
        description=clean["description"],
        hs_code_declared=clean["hs_code_declared"],
        origin_country_recorded=clean.get("origin_country_recorded"),
        source_record_id=source_id,
    )
    product.identifiers.append(
        ProductIdentifier(
            scheme="SKU", value=normalize_identifier(clean["sku"]), source_record_id=source_id
        )
    )
    for ident in clean["identifiers"]:
        product.identifiers.append(ProductIdentifier(**ident, source_record_id=source_id))
    if clean["supplier_code"]:
        supplier_id = session.scalar(
            select(Supplier.id).where(
                Supplier.workspace_id == workspace_id,
                Supplier.supplier_code == clean["supplier_code"],
            )
        )
        if supplier_id:
            product.supplier_links.append(
                SupplierProductRelationship(
                    supplier_id=supplier_id, relation=clean["relation"], source_record_id=source_id
                )
            )
    session.add(product)
