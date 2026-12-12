"""Tables: workspace, users, suppliers, products, imports, provenance, documents, audit.

Design rules (see docs/05-data-model.md):
- Every top-level table carries workspace_id, so every query can be scoped.
- Every imported fact points to a source_record (file + sheet + row).
- Values are stored "as given" next to a normalised copy used for search/matching.
"""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    CHAR,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Numeric,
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
DOC_TYPES = (
    "invoice",
    "origin_declaration",
    "origin_certificate",
    "tech_sheet",
    "bom",
    "packing_list",
    "other",
)
DOC_STATUSES = ("extracted", "no_text")  # no_text: likely a scan; OCR is future work
EXTRACTION_METHODS = ("rule", "llm", "manual")
REVIEW_STATUSES = ("pending", "confirmed", "corrected", "rejected")
MATCH_ENTITY_TYPES = ("supplier", "product")
MATCH_METHODS = ("exact_id", "normalized_name", "similarity")
MATCH_STATUSES = ("pending", "confirmed", "rejected")
# What a claim is about. There is deliberately no "established_origin": only a human
# review decision can establish origin (CLAUDE.md, D-003).
CLAIM_TYPES = (
    "hq_country",
    "operating_country",
    "ship_from_country",
    "manufacturing_country",
    "declared_origin",
    "manufacturer",
)
CLAIM_SOURCE_KINDS = ("document", "master_data")
CLAIM_STATUSES = ("unreviewed", "accepted", "disputed")
ORIGIN_KINDS = ("non_preferential", "preferential", "not_stated")  # D-048
EVIDENCE_RELATIONS = ("supports", "contradicts", "context")
FLAG_SEVERITIES = ("info", "low", "medium", "high")
FLAG_STATUSES = ("open", "resolved")  # resolved = the rule no longer fires
# Why a flag was resolved (D-046): a corrected value and a removed document are not the same.
FLAG_RESOLVED_REASONS = ("data_changed", "document_removed", "rule_disabled", "rule_changed")
FLAG_REVIEW_STATUSES = ("unreviewed", "accepted", "dismissed", "needs_info")
DIMENSIONS = (
    "evidence_completeness",
    "data_consistency",
    "supplier_identity",
    "document_freshness",
    "origin_conflict",
)
# "case": the analyst's conclusion on the whole case (establish_origin, D-047).
REVIEW_TARGETS = ("flag", "claim", "extraction", "match", "case")
REVIEW_DECISIONS = ("accept", "dismiss", "needs_info", "correct", "establish_origin")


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
    # The uploaded file itself (max 5 MB), so a corrected copy can be built (D-044).
    # Deferred: list and detail queries never load it.
    original_file: Mapped[bytes | None] = mapped_column(LargeBinary, deferred=True)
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
    # For document sources: the document and the extracted field the fact came from.
    document_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("document.id"), index=True)
    extraction_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("document_extraction.id"), index=True
    )
    # {"file", "sheet", "row"} for spreadsheets; {"file", "page", "start", "end", "field"}
    # for documents.
    locator: Mapped[dict[str, Any]] = mapped_column(JSONB)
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
    # Country of origin as recorded in the customer's own system (e.g. an ERP field).
    # Only a statement: it may have been copied from the supplier's HQ country (R003).
    origin_country_recorded: Mapped[str | None] = mapped_column(CHAR(2))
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
    """One investigation: a supplier + product, its documents, matches and claims."""

    __tablename__ = "investigation_case"

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspace.id"), index=True)
    title: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(str_enum("case_status", *CASE_STATUSES))
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("supplier.id"))
    product_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("product.id"))
    check_date: Mapped[date | None] = mapped_column(Date)
    jurisdiction: Mapped[str | None] = mapped_column(String(32))
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("app_user.id"))
    # Optional period the case covers (both or neither), set by a person (D-054).
    period_start: Mapped[date | None] = mapped_column(Date)
    period_end: Mapped[date | None] = mapped_column(Date)
    # Archived cases are hidden from Today and the Cases list, never deleted (D-055).
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    archived_by: Mapped[str | None] = mapped_column(String(320))

    supplier: Mapped[Supplier | None] = relationship()
    product: Mapped[Product | None] = relationship()


class CaseEvent(IdMixin, Base):
    __tablename__ = "case_event"

    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("investigation_case.id", ondelete="CASCADE"), index=True
    )
    type: Mapped[str] = mapped_column(String(64))
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)


# ---------------------------------------------------------------- documents


class Document(IdMixin, Base):
    """One uploaded PDF. The file is stored on disk under its SHA-256 hash."""

    __tablename__ = "document"
    __table_args__ = (UniqueConstraint("workspace_id", "sha256"),)

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspace.id"), index=True)
    # Cases get their own screens in Stage 4/5; until then a document may have no case.
    case_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("investigation_case.id"), index=True
    )
    file_name: Mapped[str] = mapped_column(String(255))  # as uploaded; shown only, never a path
    doc_type: Mapped[str] = mapped_column(str_enum("doc_type", *DOC_TYPES))
    doc_type_source: Mapped[str] = mapped_column(String(16))  # "detected" | "user"
    status: Mapped[str] = mapped_column(str_enum("doc_status", *DOC_STATUSES))
    sha256: Mapped[str] = mapped_column(CHAR(64))
    mime: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int] = mapped_column(Integer)
    page_count: Mapped[int] = mapped_column(Integer)
    storage_path: Mapped[str] = mapped_column(String(255))  # relative to settings.upload_dir
    extractor_version: Mapped[str] = mapped_column(String(32))
    uploaded_by: Mapped[str] = mapped_column(String(320))

    pages: Mapped[list["DocumentPage"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="DocumentPage.page_number",
    )
    extractions: Mapped[list["DocumentExtraction"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        order_by=lambda: [DocumentExtraction.page_number, DocumentExtraction.span_start],
    )


class DocumentPage(IdMixin, Base):
    """Text of one page. Treated as untrusted data: shown as text, never run or obeyed."""

    __tablename__ = "document_page"
    __table_args__ = (UniqueConstraint("document_id", "page_number"),)

    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("document.id", ondelete="CASCADE"), index=True
    )
    page_number: Mapped[int] = mapped_column(Integer)  # 1-based
    text: Mapped[str] = mapped_column(Text)

    document: Mapped[Document] = relationship(back_populates="pages")


class DocumentExtraction(IdMixin, Base):
    """One field found in a document, with exactly where it was found.

    span_start/span_end are character offsets into document_page.text for that page,
    so page.text[span_start:span_end] is the exact text the value came from.
    The machine's value is never overwritten: a reviewer's fix goes in corrected_value.
    """

    __tablename__ = "document_extraction"

    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("document.id", ondelete="CASCADE"), index=True
    )
    field_name: Mapped[str] = mapped_column(String(64))  # e.g. declared_origin, part_number
    raw_value: Mapped[str] = mapped_column(Text)  # exactly as printed
    normalized_value: Mapped[str | None] = mapped_column(Text)  # None if it could not be read
    details: Mapped[dict[str, Any] | None] = mapped_column(JSONB)  # structured parts (BOM line)
    page_number: Mapped[int] = mapped_column(Integer)
    span_start: Mapped[int] = mapped_column(Integer)
    span_end: Mapped[int] = mapped_column(Integer)
    method: Mapped[str] = mapped_column(str_enum("extraction_method", *EXTRACTION_METHODS))
    extractor: Mapped[str] = mapped_column(String(64))  # which pattern found it
    confidence: Mapped[Decimal] = mapped_column(Numeric(3, 2))
    confidence_reason: Mapped[str] = mapped_column(Text)
    confidence_reason_msg: Mapped[dict[str, Any] | None] = mapped_column(JSONB)  # D-041
    review_status: Mapped[str] = mapped_column(str_enum("review_status", *REVIEW_STATUSES))
    corrected_value: Mapped[str | None] = mapped_column(Text)
    review_note: Mapped[str | None] = mapped_column(Text)
    reviewed_by: Mapped[str | None] = mapped_column(String(320))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    document: Mapped[Document] = relationship(back_populates="extractions")


# ---------------------------------------------------------------- matching + claims


class EntityMatchCandidate(IdMixin, Base):
    """A possible link between a name/part number in a document and a master record.

    Only an exact identifier match is confirmed automatically (by "system"); name and
    similarity matches wait for a person (D-007). Exactly one of supplier_id /
    product_id is set, matching entity_type.
    """

    __tablename__ = "entity_match_candidate"

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspace.id"), index=True)
    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("investigation_case.id", ondelete="CASCADE"), index=True
    )
    extraction_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("document_extraction.id", ondelete="CASCADE"), index=True
    )
    entity_type: Mapped[str] = mapped_column(str_enum("match_entity_type", *MATCH_ENTITY_TYPES))
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("supplier.id"))
    product_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("product.id"))
    method: Mapped[str] = mapped_column(str_enum("match_method", *MATCH_METHODS))
    score: Mapped[Decimal] = mapped_column(Numeric(4, 3))
    features: Mapped[dict[str, Any]] = mapped_column(JSONB)  # why it matched
    status: Mapped[str] = mapped_column(str_enum("match_status", *MATCH_STATUSES))
    decided_by: Mapped[str | None] = mapped_column(String(320))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    note: Mapped[str | None] = mapped_column(Text)

    extraction: Mapped[DocumentExtraction] = relationship()
    supplier: Mapped[Supplier | None] = relationship()
    product: Mapped[Product | None] = relationship()


class OriginClaim(IdMixin, Base):
    """A statement someone made about origin, with exactly one primary source.

    A claim is not a fact: "the invoice says DE" is stored as a claim; whether DE is
    right is for a person to decide later (review decisions, Stage 5).
    """

    __tablename__ = "origin_claim"

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspace.id"), index=True)
    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("investigation_case.id", ondelete="CASCADE"), index=True
    )
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("supplier.id"))
    product_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("product.id"))
    claim_type: Mapped[str] = mapped_column(str_enum("claim_type", *CLAIM_TYPES))
    value: Mapped[str] = mapped_column(Text)  # ISO code, or normalised name for manufacturer
    value_as_printed: Mapped[str | None] = mapped_column(Text)
    asserted_by: Mapped[str] = mapped_column(Text)  # who made the statement, as written
    asserted_by_supplier_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("supplier.id"))
    asserted_on: Mapped[date | None] = mapped_column(Date)
    source_kind: Mapped[str] = mapped_column(str_enum("claim_source_kind", *CLAIM_SOURCE_KINDS))
    document_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("document.id"))
    extraction_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("document_extraction.id"))
    source_record_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("source_record.id"))
    status: Mapped[str] = mapped_column(str_enum("claim_status", *CLAIM_STATUSES))
    # Declared origins only (D-048): non_preferential | preferential | not_stated, and
    # the agreement a preferential statement names, as printed. None for other claims.
    origin_kind: Mapped[str | None] = mapped_column(str_enum("origin_kind", *ORIGIN_KINDS))
    preference_agreement: Mapped[str | None] = mapped_column(Text)

    source_record: Mapped[SourceRecord] = relationship()
    document: Mapped[Document | None] = relationship()
    evidence: Mapped[list["EvidenceItem"]] = relationship(
        back_populates="claim",
        cascade="all, delete-orphan",
        foreign_keys="EvidenceItem.claim_id",
    )


class EvidenceItem(IdMixin, Base):
    """Links a claim to a source that supports, contradicts or gives context to it."""

    __tablename__ = "evidence_item"

    claim_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("origin_claim.id", ondelete="CASCADE"), index=True
    )
    source_record_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("source_record.id"))
    # The other claim this evidence comes from (for corroboration / contradiction).
    related_claim_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("origin_claim.id", ondelete="CASCADE")
    )
    relation: Mapped[str] = mapped_column(str_enum("evidence_relation", *EVIDENCE_RELATIONS))
    excerpt: Mapped[str] = mapped_column(Text)
    created_by: Mapped[str] = mapped_column(String(16))  # "system" | "user"

    claim: Mapped[OriginClaim] = relationship(back_populates="evidence", foreign_keys=[claim_id])
    source_record: Mapped[SourceRecord] = relationship()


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


# ---------------------------------------------------------------- rules, flags, reviews


class RuleDefinition(IdMixin, Base):
    """The active settings of one rule in one workspace.

    The logic lives in app/rules (versioned code); thresholds live here, so they can
    change without a code change. Rows are created from the code defaults on first use.
    """

    __tablename__ = "rule_definition"
    __table_args__ = (UniqueConstraint("workspace_id", "rule_id"),)

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspace.id"), index=True)
    rule_id: Mapped[str] = mapped_column(String(8))  # "R001"
    enabled: Mapped[bool] = mapped_column(default=True)
    params: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)


class RiskFlag(IdMixin, Base):
    """A problem a rule found in a case, with the rule id and version that found it.

    fingerprint identifies "the same finding" across re-runs (e.g. R006 on one
    document), so a person's decision on a flag survives re-analysis.
    """

    __tablename__ = "risk_flag"
    __table_args__ = (UniqueConstraint("case_id", "fingerprint"),)

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspace.id"), index=True)
    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("investigation_case.id", ondelete="CASCADE"), index=True
    )
    rule_id: Mapped[str] = mapped_column(String(8))
    rule_version: Mapped[str] = mapped_column(String(16))
    fingerprint: Mapped[str] = mapped_column(String(200))
    severity: Mapped[str] = mapped_column(str_enum("flag_severity", *FLAG_SEVERITIES))
    dimension: Mapped[str] = mapped_column(str_enum("flag_dimension", *DIMENSIONS))
    title: Mapped[str] = mapped_column(Text)
    explanation: Mapped[str] = mapped_column(Text)  # from a template, never an LLM
    # The same texts as messages (key + values, app/i18n), so the API can show them in
    # another language. Null on rows saved before D-041: those stay English.
    title_msg: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    explanation_msg: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    suggested_action: Mapped[str] = mapped_column(Text)
    inputs: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)  # values the rule used
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("supplier.id"))
    product_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("product.id"))
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("document.id", ondelete="SET NULL")
    )
    status: Mapped[str] = mapped_column(str_enum("flag_status", *FLAG_STATUSES))
    # Set when status becomes "resolved", cleared when the flag opens again (D-046).
    resolved_reason: Mapped[str | None] = mapped_column(
        str_enum("flag_resolved_reason", *FLAG_RESOLVED_REASONS)
    )
    # Document readings in the evidence that nobody has checked and that were read with
    # low confidence (D-050): the flag may be wrong until a person confirms them.
    # A list of {extraction_id, document_id, field, raw_value, read_as, confidence, label};
    # null on rows saved before D-050.
    unconfirmed_readings: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    review_status: Mapped[str] = mapped_column(
        str_enum("flag_review_status", *FLAG_REVIEW_STATUSES)
    )
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # When a person marked the supplier as asked about this flag (chase list, D-057).
    # Counts only if it is after the flag's latest "needs_info" decision.
    info_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    info_requested_by: Mapped[str | None] = mapped_column(String(320))

    evidence: Mapped[list["FlagEvidence"]] = relationship(
        back_populates="flag", cascade="all, delete-orphan", order_by="FlagEvidence.position"
    )


class FlagEvidence(IdMixin, Base):
    """One piece of evidence behind a flag: where it is and what it says.

    The location is copied (document, page, span, excerpt), so the trace still works
    after claims are rebuilt.
    """

    __tablename__ = "flag_evidence"

    flag_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("risk_flag.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int] = mapped_column(Integer, default=0)
    source_record_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("source_record.id", ondelete="SET NULL")
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("document.id", ondelete="SET NULL")
    )
    extraction_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("document_extraction.id", ondelete="SET NULL")
    )
    label: Mapped[str] = mapped_column(Text)  # "case3_invoice.pdf · page 1"
    page: Mapped[int | None] = mapped_column(Integer)
    span_start: Mapped[int | None] = mapped_column(Integer)
    span_end: Mapped[int | None] = mapped_column(Integer)
    excerpt: Mapped[str | None] = mapped_column(Text)
    note: Mapped[str] = mapped_column(Text)  # what this evidence shows, e.g. "declares DE"
    note_msg: Mapped[dict[str, Any] | None] = mapped_column(JSONB)  # same note as a message

    flag: Mapped[RiskFlag] = relationship(back_populates="evidence")


class ReviewDecision(IdMixin, Base):
    """A person's decision on a flag (later also claims, extractions, matches).

    Append-only: a new decision is a new row; the target keeps the latest status.
    `establish_origin` is the only way an origin can ever be established.
    """

    __tablename__ = "review_decision"

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspace.id"), index=True)
    # RESTRICT: the database refuses to delete a case that has decisions, even if one
    # is written between the app's check and the delete (D-055).
    case_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("investigation_case.id", ondelete="RESTRICT"), index=True
    )
    target_type: Mapped[str] = mapped_column(str_enum("review_target", *REVIEW_TARGETS))
    target_id: Mapped[uuid.UUID] = mapped_column(index=True)
    decision: Mapped[str] = mapped_column(str_enum("review_decision_kind", *REVIEW_DECISIONS))
    note: Mapped[str | None] = mapped_column(Text)
    # For a flag: what the person saw when deciding (rule version, values, evidence), D-046.
    payload: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    decided_by: Mapped[str] = mapped_column(String(320))


# ---------------------------------------------------------------- narratives (Stage 6)

NARRATIVE_METHODS = ("llm", "template")


class Narrative(IdMixin, Base):
    """A plain-English case summary, written by an LLM or by the fixed template.

    Append-only: each "Generate" adds a row; the screen shows the newest. `evidence`
    is a snapshot of what each citation id (EV-1, FL-1, ...) meant at that moment,
    because claim ids change on every analysis (D-022). The metadata columns make a
    run reproducible: which provider/model, which prompt version, the prompt's hash.
    """

    __tablename__ = "narrative"

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspace.id"), index=True)
    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("investigation_case.id", ondelete="CASCADE"), index=True
    )
    method: Mapped[str] = mapped_column(str_enum("narrative_method", *NARRATIVE_METHODS))
    provider: Mapped[str] = mapped_column(String(32))  # "none", "ollama", ...
    model: Mapped[str | None] = mapped_column(String(100))
    prompt_version: Mapped[str] = mapped_column(String(32))
    prompt_hash: Mapped[str | None] = mapped_column(CHAR(64))  # sha256 of the prompt sent
    attempts: Mapped[int] = mapped_column(Integer, default=0)  # LLM calls made (0 = none)
    tokens_in: Mapped[int | None] = mapped_column(Integer)
    tokens_out: Mapped[int | None] = mapped_column(Integer)
    cost_estimate: Mapped[Decimal] = mapped_column(Numeric(10, 4), default=Decimal("0"))
    fallback_reason: Mapped[str | None] = mapped_column(Text)  # why the template was used
    content: Mapped[dict[str, Any]] = mapped_column(JSONB)  # validated NarrativeDraft
    # Template summaries only: the same draft as messages, so it can be shown in Spanish
    # (D-041). Null for LLM summaries (they stay in the language they were written in).
    content_msg: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    evidence: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)  # citation id -> source
    created_by: Mapped[str] = mapped_column(String(320))


# ---------------------------------------------------------------- checklist (Stage 9.1)


class DocumentRequirement(IdMixin, Base):
    """One document the workspace needs to have from a supplier (D-043).

    A person adds it ("we need an origin declaration from Quorvane for PRD-1001").
    With product_id empty it covers everything the supplier sends. The app only
    checks whether a matching document is on file and when it stops being valid;
    it never decides which documents are legally required.
    """

    __tablename__ = "document_requirement"
    __table_args__ = (
        # One row per supplier + product + type. NULLS NOT DISTINCT (PostgreSQL 15+)
        # so two supplier-wide rows of the same type also count as duplicates.
        UniqueConstraint(
            "workspace_id",
            "supplier_id",
            "product_id",
            "doc_type",
            name="uq_document_requirement_item",
            postgresql_nulls_not_distinct=True,
        ),
    )

    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspace.id"), index=True)
    supplier_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("supplier.id", ondelete="CASCADE"), index=True
    )
    product_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("product.id", ondelete="CASCADE"), index=True
    )
    doc_type: Mapped[str] = mapped_column(str_enum("required_doc_type", *DOC_TYPES))
    note: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[str] = mapped_column(String(320))
    # Stage 9.2: when someone last asked the supplier for it (they send the email
    # themselves; the app never sends anything).
    last_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_requested_by: Mapped[str | None] = mapped_column(String(320))

    supplier: Mapped[Supplier] = relationship()
    product: Mapped[Product | None] = relationship()
