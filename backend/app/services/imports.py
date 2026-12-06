"""Import workflow: upload -> mapping + validation -> commit.

1. create_import: parse the file, store its rows on an import_batch, suggest a mapping.
2. apply_mapping: validate every row with that mapping; store the report.
3. commit_import: write the valid rows. Each row gets a source_record (file, sheet, row)
   and every supplier/product/alias/identifier points back to it (provenance).
"""

import hashlib
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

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
from app.services.import_rules import mapping_problems, suggest_mapping, validate_rows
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
        mapping=suggest_mapping(kind, parsed.columns),
    )
    session.add(batch)
    session.commit()
    return batch


def preview_rows(batch: ImportBatch) -> list[dict[str, Any]]:
    return batch.raw_rows[:PREVIEW_ROWS]


def apply_mapping(session: Session, batch: ImportBatch, mapping: dict[str, str]) -> ImportBatch:
    if batch.status == "committed":
        raise ImportProblem("already_committed", "This import was already committed.")
    problems = mapping_problems(batch.kind, mapping, batch.columns)
    if problems:
        raise ImportProblem(
            "invalid_mapping", "The column mapping is not valid.", {"problems": problems}
        )

    if batch.kind == "suppliers":
        existing = _existing(session, Supplier.supplier_code, Supplier.workspace_id, batch)
        known_suppliers = None
    else:
        existing = _existing(session, Product.sku, Product.workspace_id, batch)
        known_suppliers = _existing(session, Supplier.supplier_code, Supplier.workspace_id, batch)

    batch.mapping = mapping
    batch.validation_report = validate_rows(
        batch.kind,
        batch.sheet_name or "",
        batch.raw_rows,
        mapping,
        existing_keys=existing,
        known_supplier_codes=known_suppliers,
    )
    batch.status = "validated"
    session.commit()
    return batch


def _existing(session: Session, column, workspace_column, batch: ImportBatch) -> set[str]:
    return set(session.scalars(select(column).where(workspace_column == batch.workspace_id)))


def commit_import(session: Session, batch: ImportBatch, actor: str) -> dict[str, int]:
    if batch.status == "committed":
        raise ImportProblem("already_committed", "This import was already committed.")
    if batch.status != "validated" or not batch.validation_report:
        raise ImportProblem("not_validated", "Submit a column mapping before committing.")

    raw_by_row = {r["row"]: r["values"] for r in batch.raw_rows}
    created = 0
    skipped = 0
    for result in batch.validation_report["rows"]:
        if not result["valid"]:
            skipped += 1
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
        if batch.kind == "suppliers":
            _write_supplier(session, batch.workspace_id, result["clean"], source.id)
        else:
            _write_product(session, batch.workspace_id, result["clean"], source.id)
        created += 1

    batch.status = "committed"
    batch.committed_at = datetime.now(UTC)
    summary = {"created": created, "skipped": skipped}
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
