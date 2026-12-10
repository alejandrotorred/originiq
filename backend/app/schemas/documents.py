"""API shapes for documents, pages and extracted fields."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.catalog import ORM

DocType = Literal[
    "invoice",
    "origin_declaration",
    "origin_certificate",
    "tech_sheet",
    "bom",
    "packing_list",
    "other",
]


class DocumentSummary(ORM):
    id: uuid.UUID
    file_name: str
    doc_type: str
    doc_type_source: str
    status: str
    page_count: int
    size_bytes: int
    sha256: str
    created_at: datetime
    field_count: int
    pending_count: int
    low_confidence_count: int
    case_id: uuid.UUID | None  # the case this document is attached to, if any


class PageOut(ORM):
    page_number: int
    text: str  # untrusted: render as plain text only


class ExtractionOut(ORM):
    id: uuid.UUID
    field_name: str
    raw_value: str
    normalized_value: str | None
    corrected_value: str | None
    value: str | None  # what later stages use: the correction if any, else the machine value
    details: dict[str, Any] | None
    page_number: int
    span_start: int
    span_end: int
    method: str
    extractor: str
    confidence: Decimal
    confidence_reason: str
    low_confidence: bool
    review_status: str
    review_note: str | None
    reviewed_by: str | None
    reviewed_at: datetime | None


class DocumentDetail(DocumentSummary):
    case_title: str | None = None  # title of the case it belongs to (detail screen only)
    extractor_version: str
    uploaded_by: str
    pages: list[PageOut]
    extractions: list[ExtractionOut]


class ReviewIn(BaseModel):
    action: Literal["confirm", "correct", "reject"]
    value: str | None = Field(default=None, max_length=500)
    note: str | None = Field(default=None, max_length=1000)
