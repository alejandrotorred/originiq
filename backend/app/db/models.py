"""Stage 2 tables: workspace, users, suppliers, products, imports, provenance, audit.

Design rules (see docs/05-data-model.md):
- Every top-level table carries workspace_id, so every query can be scoped.
- Every imported fact points to a source_record (file + sheet + row).
- Values are stored "as given" next to a normalised copy used for search/matching.
"""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    CHAR,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, IdMixin, str_enum

SUPPLIER_ROLES = ("manufacturer", "trader", "distributor", "unknown")
ADDRESS_TYPES = ("registered", "operating", "ship_from", "facility")
RELATIONS = ("manufactures", "sells", "distributes")
IMPORT_KINDS = ("suppliers", "products")
IMPORT_STATUSES = ("uploaded", "validated", "committed")
SOURCE_KINDS = ("spreadsheet_row", "document_page", "manual_entry")
CASE_STATUSES = ("open", "in_review", "needs_info", "closed")


class Workspace(IdMixin, Base):
    __tablename__ = "workspace"

    name: Mapped[str] = mapped_column(String(200), unique=True)
    is_demo: Mapped[bool] = mapped_column(default=False)


class AppUser(IdMixin, Base):
    __tablename__ = "app_user"

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspace.id"), index=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    display_name: Mapped[str] = mapped_column(String(200))


# ---------------------------------------------------------------- imports + provenance


class ImportBatch(IdMixin, Base):
    """One uploaded spreadsheet. Holds parsed rows until the user commits them."""

    __tablename__ = "import_batch"

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspace.id"), index=True)
    kind: Mapped[str] = mapped_column(str_enum("import_kind", *IMPORT_KINDS))
    status: Mapped[str] = mapped_column(str_enum("import_status", *IMPORT_STATUSES))
    file_name: Mapped[str] = mapped_column(String(255))
    sha256: Mapped[str] = mapped_column(CHAR(64))
    sheet_name: Mapped[str | None] = mapped_column(String(100))
    columns: Mapped[list[str]] = mapped_column(JSONB)
    # Parsed rows: [{"row": 2, "values": {"Legal name": "..."}}]. Kept so mapping
    # and commit can run later without storing the original file on disk.
    raw_rows: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    mapping: Mapped[dict[str, str] | None] = mapped_column(JSONB)
    validation_report: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    committed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SourceRecord(IdMixin, Base):
    """Where a fact came from: a spreadsheet row now, a document page later."""

    __tablename__ = "source_record"

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspace.id"), index=True)
    kind: Mapped[str] = mapped_column(str_enum("source_kind", *SOURCE_KINDS))
    import_batch_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("import_batch.id"), index=True
    )
    locator: Mapped[dict[str, Any]] = mapped_column(JSONB)  # {"sheet": ..., "row": ...}
    raw: Mapped[dict[str, Any]] = mapped_column(JSONB)  # the row exactly as read
    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    import_batch: Mapped[ImportBatch | None] = relationship()


# ---------------------------------------------------------------- suppliers


class Supplier(IdMixin, Base):
    __tablename__ = "supplier"
    __table_args__ = (UniqueConstraint("workspace_id", "supplier_code"),)

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspace.id"), index=True)
    supplier_code: Mapped[str] = mapped_column(String(64))  # internal ID from the ERP export
    legal_name: Mapped[str] = mapped_column(Text)
    normalized_name: Mapped[str] = mapped_column(Text, index=True)
    hq_country: Mapped[str | None] = mapped_column(CHAR(2))
    role: Mapped[str] = mapped_column(str_enum("supplier_role", *SUPPLIER_ROLES))
    source_record_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("source_record.id"))

    aliases: Mapped[list["SupplierAlias"]] = relationship(
        back_populates="supplier", cascade="all, delete-orphan"
    )
    identifiers: Mapped[list["SupplierIdentifier"]] = relationship(
        back_populates="supplier", cascade="all, delete-orphan"
    )
    addresses: Mapped[list["SupplierAddress"]] = relationship(
        back_populates="supplier", cascade="all, delete-orphan"
    )
    source_record: Mapped[SourceRecord] = relationship()


class SupplierAlias(IdMixin, Base):
    __tablename__ = "supplier_alias"

    supplier_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("supplier.id", ondelete="CASCADE"), index=True
    )
    alias: Mapped[str] = mapped_column(Text)
    normalized_alias: Mapped[str] = mapped_column(Text, index=True)
    source_record_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("source_record.id"))

    supplier: Mapped[Supplier] = relationship(back_populates="aliases")


class SupplierIdentifier(IdMixin, Base):
    __tablename__ = "supplier_identifier"
    __table_args__ = (Index("ix_supplier_identifier_scheme_value", "scheme", "value"),)

    supplier_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("supplier.id", ondelete="CASCADE"), index=True
    )
    scheme: Mapped[str] = mapped_column(String(32))  # VAT, DUNS, EORI, internal
    value: Mapped[str] = mapped_column(String(64))  # normalised (upper case, no spaces)
    source_record_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("source_record.id"))

    supplier: Mapped[Supplier] = relationship(back_populates="identifiers")


class SupplierAddress(IdMixin, Base):
    __tablename__ = "supplier_address"

    supplier_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("supplier.id", ondelete="CASCADE"), index=True
    )
    type: Mapped[str] = mapped_column(str_enum("address_type", *ADDRESS_TYPES))
    line: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(String(200))
    country: Mapped[str] = mapped_column(CHAR(2))
    source_record_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("source_record.id"))

    supplier: Mapped[Supplier] = relationship(back_populates="addresses")


# ---------------------------------------------------------------- products


class Product(IdMixin, Base):
    __tablename__ = "product"
    __table_args__ = (UniqueConstraint("workspace_id", "sku"),)

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspace.id"), index=True)
    sku: Mapped[str] = mapped_column(String(64))
    name: Mapped[str] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)
    # As declared by a source. The system never computes a tariff code.
    hs_code_declared: Mapped[str | None] = mapped_column(String(12))
    source_record_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("source_record.id"))

    identifiers: Mapped[list["ProductIdentifier"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    supplier_links: Mapped[list["SupplierProductRelationship"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    source_record: Mapped[SourceRecord] = relationship()


class ProductIdentifier(IdMixin, Base):
    __tablename__ = "product_identifier"
    __table_args__ = (Index("ix_product_identifier_scheme_value", "scheme", "value"),)

    product_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("product.id", ondelete="CASCADE"), index=True
    )
    scheme: Mapped[str] = mapped_column(String(32))  # SKU, MPN, GTIN, customer_part
    value: Mapped[str] = mapped_column(String(64))
    source_record_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("source_record.id"))

    product: Mapped[Product] = relationship(back_populates="identifiers")


class SupplierProductRelationship(IdMixin, Base):
    __tablename__ = "supplier_product_relationship"

    supplier_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("supplier.id", ondelete="CASCADE"), index=True
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("product.id", ondelete="CASCADE"), index=True
    )
    relation: Mapped[str] = mapped_column(str_enum("relation", *RELATIONS))
    source_record_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("source_record.id"))

    product: Mapped[Product] = relationship(back_populates="supplier_links")
    supplier: Mapped[Supplier] = relationship()


# ---------------------------------------------------------------- cases + audit


class InvestigationCase(IdMixin, Base):
    """Created now so case_event has a parent; used from Stage 3 on."""

    __tablename__ = "investigation_case"

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspace.id"), index=True)
    title: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(str_enum("case_status", *CASE_STATUSES))
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("supplier.id"))
    product_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("product.id"))
    check_date: Mapped[date | None] = mapped_column(Date)
    jurisdiction: Mapped[str | None] = mapped_column(String(32))
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("app_user.id"))


class CaseEvent(IdMixin, Base):
    __tablename__ = "case_event"

    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("investigation_case.id", ondelete="CASCADE"), index=True
    )
    type: Mapped[str] = mapped_column(String(64))
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)


class AuditLog(IdMixin, Base):
    """Append-only record of who changed what. Never updated or deleted by the app."""

    __tablename__ = "audit_log"

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspace.id"), index=True)
    actor: Mapped[str] = mapped_column(String(320))
    action: Mapped[str] = mapped_column(String(64))
    entity_type: Mapped[str] = mapped_column(String(64))
    entity_id: Mapped[uuid.UUID | None] = mapped_column()
    before: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    after: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
