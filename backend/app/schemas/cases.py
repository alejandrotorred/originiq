"""API shapes for cases, match candidates and origin claims."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.catalog import ORM, ProductSummary, SupplierSummary
from app.schemas.documents import DocumentSummary


class CaseIn(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    supplier_id: uuid.UUID | None = None
    product_id: uuid.UUID | None = None
    check_date: date | None = None
    jurisdiction: str | None = Field(default=None, max_length=32)
    period_start: date | None = None
    period_end: date | None = None


class PeriodIn(BaseModel):
    """Both dates set the period; both null clear it (D-054)."""

    period_start: date | None = None
    period_end: date | None = None


class DeleteCaseIn(BaseModel):
    """The person types the case title to confirm a delete (D-055)."""

    confirm_title: str = Field(max_length=300)


class CaseSummary(ORM):
    id: uuid.UUID
    title: str
    status: str
    check_date: date | None
    period_start: date | None = None
    period_end: date | None = None
    archived_at: datetime | None = None
    supplier: SupplierSummary | None
    product: ProductSummary | None
    document_count: int
    pending_matches: int
    claim_count: int
    open_flags: int
    flags_by_severity: dict[str, int]


class AttachIn(BaseModel):
    document_id: uuid.UUID


class MatchEntity(BaseModel):
    id: uuid.UUID
    code: str  # supplier code or SKU
    label: str  # legal name or product name


class MatchOut(BaseModel):
    id: uuid.UUID
    extraction_id: uuid.UUID
    document_id: uuid.UUID
    document_name: str
    page_number: int
    mention_field: str
    mention_text: str  # exactly as printed
    entity_type: str
    entity: MatchEntity
    method: str
    score: Decimal
    features: dict[str, Any]
    status: str
    decided_by: str | None
    decided_at: datetime | None
    note: str | None


class MentionOut(BaseModel):
    """A field in a document with no usable match or value yet."""

    extraction_id: uuid.UUID
    document_id: uuid.UUID
    document_name: str
    field_name: str
    raw_value: str


class SetAsideOut(MentionOut):
    """An origin line about another part number in a multi-product document (D-052)."""

    value: str | None  # as reviewed (correction, else the reading)
    part_number: str  # the part number printed above it


class SourceRef(BaseModel):
    kind: str  # "document_page" | "spreadsheet_row"
    label: str  # e.g. "case2_invoice.pdf · page 1" or "suppliers.csv · row 3"
    document_id: uuid.UUID | None
    page: int | None
    span_start: int | None
    span_end: int | None
    excerpt: str | None


class EvidenceOut(BaseModel):
    relation: str
    related_claim_id: uuid.UUID | None
    excerpt: str
    source: SourceRef


class ClaimOut(BaseModel):
    id: uuid.UUID
    claim_type: str
    value: str
    value_as_printed: str | None
    asserted_by: str
    asserted_by_supplier_id: uuid.UUID | None
    asserted_on: date | None
    source_kind: str
    status: str
    source: SourceRef
    evidence: list[EvidenceOut]
    # Declared origins only (D-048): non_preferential | preferential | not_stated.
    origin_kind: str | None = None
    preference_agreement: str | None = None


class FlagEvidenceOut(BaseModel):
    label: str
    note: str
    document_id: uuid.UUID | None
    extraction_id: uuid.UUID | None
    page: int | None
    span_start: int | None
    span_end: int | None
    excerpt: str | None


class UnconfirmedReadingOut(BaseModel):
    """A low-confidence document reading, not yet reviewed, that a flag rests on (D-050)."""

    extraction_id: uuid.UUID
    document_id: uuid.UUID
    field: str
    field_label: str  # the field in words, in the requested language
    raw_value: str  # as printed
    read_as: str | None  # what OriginIQ understood (None = not understood)
    confidence: str
    label: str  # "file.pdf · page 1"


class FlagDecisionOut(BaseModel):
    decision: str  # accept | dismiss | needs_info | reopened (by the system, D-046)
    note: str | None
    decided_by: str
    decided_at: datetime
    inputs_then: dict[str, Any] | None = None  # reopened: values the earlier decision saw


class FlagOut(BaseModel):
    id: uuid.UUID
    rule_id: str
    rule_version: str
    rule_name: str
    rule_description: str
    severity: str
    dimension: str
    title: str
    explanation: str
    suggested_action: str
    inputs: dict[str, Any]
    document_id: uuid.UUID | None
    status: str  # open | resolved
    # data_changed | document_removed | rule_disabled | rule_changed; null if open or older
    resolved_reason: str | None = None
    # Not empty: the flag depends on readings nobody has confirmed yet (D-050).
    unconfirmed_readings: list[UnconfirmedReadingOut] = []
    review_status: str
    first_seen_at: datetime
    last_seen_at: datetime
    evidence: list[FlagEvidenceOut]
    decisions: list[FlagDecisionOut]
    # When the supplier was asked about it after its latest needs_info decision (D-057).
    info_requested_at: datetime | None = None
    info_requested_by: str | None = None


class DimensionOut(BaseModel):
    key: str
    status: str  # good | warn | bad | unknown
    inputs: dict[str, Any]


class FlagDecisionIn(BaseModel):
    decision: Literal["accept", "dismiss", "needs_info"]
    note: str | None = Field(default=None, max_length=2000)


class RuleOut(BaseModel):
    rule_id: str
    version: str
    name: str
    severity: str
    dimension: str
    description: str
    suggested_action: str
    enabled: bool
    params: dict[str, Any]


class ConclusionEvidenceOut(BaseModel):
    """A statement the analyst based the conclusion on, as it was then (a copy)."""

    claim_type: str
    value: str
    value_as_printed: str | None
    asserted_by: str
    origin_kind: str | None = None  # D-048; None in conclusions saved before it
    preference_agreement: str | None = None
    label: str
    excerpt: str | None
    document_id: uuid.UUID | None
    still_in_case: bool  # False: a later analysis no longer finds this statement


class ConclusionFlagOut(BaseModel):
    rule_id: str
    title: str
    review_status: str


class ConclusionOut(BaseModel):
    """The analyst's conclusion (D-047): recorded by a person, never by the system."""

    id: uuid.UUID
    country: str
    origin_kind: str  # non_preferential | preferential
    framework: str | None
    jurisdiction: str | None
    valid_until: date | None
    expired: bool  # valid_until is before the case's check date (or today)
    note: str | None
    decided_by: str
    decided_at: datetime
    evidence: list[ConclusionEvidenceOut]
    open_high_flags: list[ConclusionFlagOut]  # high flags still open when it was recorded


class ConclusionIn(BaseModel):
    country: str = Field(min_length=2, max_length=60)
    origin_kind: Literal["non_preferential", "preferential"]
    framework: str | None = Field(default=None, max_length=200)
    claim_ids: list[uuid.UUID] = Field(min_length=1, max_length=50)
    valid_until: date | None = None
    note: str | None = Field(default=None, max_length=2000)


class CaseDetail(BaseModel):
    id: uuid.UUID
    title: str
    status: str
    check_date: date | None
    jurisdiction: str | None
    period_start: date | None = None
    period_end: date | None = None
    # Earliest and latest invoice date in the case: offered, never applied (D-054).
    suggested_period_start: date | None = None
    suggested_period_end: date | None = None
    archived_at: datetime | None = None
    archived_by: str | None = None
    # Delete is allowed only while nobody has decided anything on the case (D-055).
    can_delete: bool = True
    supplier: SupplierSummary | None
    product: ProductSummary | None
    documents: list[DocumentSummary]
    matches: list[MatchOut]
    unmatched: list[MentionOut]
    needs_review: list[MentionOut]
    # Origin lines left out because they are about another part number (D-052).
    set_aside: list[SetAsideOut] = []
    claims: list[ClaimOut]
    flags: list[FlagOut]
    dimensions: list[DimensionOut]
    analyzed_at: datetime | None
    # The analyst's conclusions, newest first; the first one is the current one (D-047).
    conclusions: list[ConclusionOut] = []
    # The one thing to do next, same rule as the Today screen (services/overview.py).
    next_step: str = "add_documents"
    # Open flags whose latest decision is "needs more information" (waiting_for_info).
    waiting_flags: int = 0
    waiting_rules: list[str] = []
    waiting_since: datetime | None = None
    waiting_asked_at: datetime | None = None  # set only when every waiting flag was asked


class AnalyzeOut(BaseModel):
    new_candidates: int
    claims: int
    evidence: int
    contradictions: int
    open_flags: int
    new_flags: int
    resolved_flags: int
    case: CaseDetail


class MatchDecisionIn(BaseModel):
    decision: Literal["confirm", "reject"]
    note: str | None = Field(default=None, max_length=1000)
