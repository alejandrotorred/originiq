"""API response/request shapes for workspaces, imports, suppliers and products."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class WorkspaceOut(ORM):
    id: uuid.UUID
    name: str
    is_demo: bool


# ---------------------------------------------------------------- imports


class FieldSpecOut(BaseModel):
    name: str
    label: str
    required: bool


class ImportIssue(BaseModel):
    sheet: str
    row: int
    field: str
    column: str | None
    severity: Literal["error", "warning"]
    code: str
    message: str
    value: Any = None


class RowChange(BaseModel):
    """One field a re-imported row changes on a saved record (D-044)."""

    row: int
    code: str
    field: str
    column: str
    before: Any = None
    after: Any = None


class ValidationSummary(BaseModel):
    total_rows: int
    valid_rows: int
    invalid_rows: int
    # Reports saved before D-044 lack these: every valid row was new then.
    new_rows: int | None = None
    updated_rows: int = 0
    unchanged_rows: int = 0
    not_in_file: list[str] = []
    changes: list[RowChange] = []
    error_count: int
    warning_count: int
    issues: list[ImportIssue]


class ImportOut(BaseModel):
    id: uuid.UUID
    kind: str
    status: str
    file_name: str
    sheet_name: str | None
    columns: list[str]
    fields: list[FieldSpecOut]
    mapping: dict[str, str]
    row_count: int
    preview: list[dict[str, Any]]
    validation: ValidationSummary | None = None
    can_download_corrected: bool = False
    created_at: datetime
    committed_at: datetime | None


class MappingIn(BaseModel):
    # {field name: file column}, e.g. {"legal_name": "Company Name"}
    mapping: dict[str, str] = Field(max_length=50)


class CommitOut(BaseModel):
    import_id: uuid.UUID
    created: int
    updated: int = 0
    unchanged: int = 0
    skipped: int


# ---------------------------------------------------------------- suppliers / products


class SourceOut(ORM):
    id: uuid.UUID
    kind: str
    locator: dict[str, Any]
    import_batch_id: uuid.UUID | None


class IdentifierOut(ORM):
    scheme: str
    value: str


class AliasOut(ORM):
    alias: str


class AddressOut(ORM):
    type: str
    line: str | None
    city: str | None
    country: str


class SupplierSummary(ORM):
    id: uuid.UUID
    supplier_code: str
    legal_name: str
    hq_country: str | None
    role: str


class SupplierDetail(SupplierSummary):
    normalized_name: str
    aliases: list[AliasOut]
    identifiers: list[IdentifierOut]
    addresses: list[AddressOut]
    source_record: SourceOut


class ProductSummary(ORM):
    id: uuid.UUID
    sku: str
    name: str
    hs_code_declared: str | None


class ProductSupplierLink(BaseModel):
    supplier_id: uuid.UUID
    supplier_code: str
    legal_name: str
    relation: str


class ProductDetail(ProductSummary):
    description: str | None
    origin_country_recorded: str | None
    identifiers: list[IdentifierOut]
    suppliers: list[ProductSupplierLink]
    source_record: SourceOut


class Page[T](BaseModel):
    items: list[T]
    total: int
    limit: int
    offset: int
