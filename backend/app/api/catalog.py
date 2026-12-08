"""Routes for workspaces, imports, suppliers and products.

Routes stay thin: check input, call a service, shape the response.
Every path includes the workspace id, and every query filters by it.
"""

import re
import uuid
from typing import Annotated, Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile
from fastapi.concurrency import run_in_threadpool

from app.api.deps import ActorDep, LocaleDep, SessionDep, WorkspaceDep
from app.db.models import ImportBatch
from app.schemas.catalog import (
    CommitOut,
    FieldSpecOut,
    ImportOut,
    MappingIn,
    Page,
    ProductDetail,
    ProductSummary,
    ProductSupplierLink,
    SupplierDetail,
    SupplierSummary,
    ValidationSummary,
    WorkspaceOut,
)
from app.services import catalog, imports, workspaces
from app.services.import_rules import FIELDS_BY_KIND
from app.services.spreadsheet import MAX_FILE_BYTES, SpreadsheetError

router = APIRouter()
Limit = Annotated[int, Query(ge=1, le=200)]
Offset = Annotated[int, Query(ge=0)]


# ---------------------------------------------------------------- workspaces


@router.get("/workspaces", response_model=list[WorkspaceOut], tags=["workspaces"])
def list_workspaces(session: SessionDep):
    return workspaces.list_workspaces(session)


# ---------------------------------------------------------------- imports


def import_out(batch: ImportBatch, locale: str = "en") -> ImportOut:
    report = batch.validation_report
    return ImportOut(
        id=batch.id,
        kind=batch.kind,
        status=batch.status,
        file_name=batch.file_name,
        sheet_name=batch.sheet_name,
        columns=batch.columns,
        fields=[
            FieldSpecOut(name=f.name, label=f.label, required=f.required)
            for f in FIELDS_BY_KIND[batch.kind]
        ],
        mapping=batch.mapping or {},
        row_count=len(batch.raw_rows),
        preview=imports.preview_rows(batch),
        validation=(
            ValidationSummary.model_validate(imports.report_for_screen(report, batch.kind, locale))
            if report
            else None
        ),
        can_download_corrected=bool(report) and batch.status in ("validated", "committed"),
        created_at=batch.created_at,
        committed_at=batch.committed_at,
    )


def get_batch(workspace: WorkspaceDep, import_id: uuid.UUID, session: SessionDep) -> ImportBatch:
    batch = session.get(ImportBatch, import_id)
    if batch is None or batch.workspace_id != workspace.id:
        raise HTTPException(status_code=404, detail="Import not found")
    return batch


BatchDep = Annotated[ImportBatch, Depends(get_batch)]


@router.post(
    "/workspaces/{workspace_id}/imports",
    response_model=ImportOut,
    status_code=201,
    tags=["imports"],
)
async def upload_import(
    workspace: WorkspaceDep,
    session: SessionDep,
    locale: LocaleDep,
    file: Annotated[UploadFile, File()],
    kind: Annotated[Literal["suppliers", "products"], Form()],
    sheet: Annotated[str | None, Form(max_length=100)] = None,
):
    data = await file.read(MAX_FILE_BYTES + 1)  # read at most one byte over the limit
    try:
        batch = await run_in_threadpool(  # parsing is blocking work: keep it off the event loop
            imports.create_import,
            session,
            workspace.id,
            kind,
            file.filename or "upload",
            data,
            sheet or None,
        )
    except SpreadsheetError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return import_out(batch, locale)


@router.get(
    "/workspaces/{workspace_id}/imports/{import_id}", response_model=ImportOut, tags=["imports"]
)
def get_import(batch: BatchDep, locale: LocaleDep):
    return import_out(batch, locale)


@router.post(
    "/workspaces/{workspace_id}/imports/{import_id}/mapping",
    response_model=ImportOut,
    tags=["imports"],
)
def submit_mapping(batch: BatchDep, body: MappingIn, session: SessionDep, locale: LocaleDep):
    return import_out(imports.apply_mapping(session, batch, body.mapping), locale)


@router.post(
    "/workspaces/{workspace_id}/imports/{import_id}/commit",
    response_model=CommitOut,
    tags=["imports"],
)
def commit(batch: BatchDep, session: SessionDep, actor: ActorDep):
    summary = imports.commit_import(session, batch, actor)
    return CommitOut(import_id=batch.id, **summary)


XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get(
    "/workspaces/{workspace_id}/imports/{import_id}/corrected",
    response_class=Response,
    responses={200: {"content": {XLSX_TYPE: {}}}},
    tags=["imports"],
)
async def corrected_file(batch: BatchDep, locale: LocaleDep):
    """The person's own file, corrected and annotated by OriginIQ (D-044). Always a new
    file; the stored upload is not changed."""
    data, name = await run_in_threadpool(imports.corrected_copy, batch, locale)
    return Response(
        content=data,
        media_type=XLSX_TYPE,
        headers={"Content-Disposition": content_disposition(name)},
    )


def content_disposition(name: str) -> str:
    """attachment; with a plain ASCII name and the full name in RFC 5987 form."""
    ascii_name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._") or "import.xlsx"
    return f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(name)}"


# ---------------------------------------------------------------- suppliers


@router.get(
    "/workspaces/{workspace_id}/suppliers",
    response_model=Page[SupplierSummary],
    tags=["suppliers"],
)
def list_suppliers(
    workspace: WorkspaceDep,
    session: SessionDep,
    q: Annotated[str | None, Query(max_length=200)] = None,
    country: Annotated[str | None, Query(min_length=2, max_length=2)] = None,
    role: Literal["manufacturer", "trader", "distributor", "unknown"] | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
):
    items, total = catalog.search_suppliers(
        session, workspace.id, q, country, role, limit=limit, offset=offset
    )
    return Page[SupplierSummary](items=items, total=total, limit=limit, offset=offset)


@router.get(
    "/workspaces/{workspace_id}/suppliers/{supplier_id}",
    response_model=SupplierDetail,
    tags=["suppliers"],
)
def supplier_detail(workspace: WorkspaceDep, supplier_id: uuid.UUID, session: SessionDep):
    supplier = catalog.get_supplier(session, workspace.id, supplier_id)
    if supplier is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return supplier


# ---------------------------------------------------------------- products


@router.get(
    "/workspaces/{workspace_id}/products",
    response_model=Page[ProductSummary],
    tags=["products"],
)
def list_products(
    workspace: WorkspaceDep,
    session: SessionDep,
    q: Annotated[str | None, Query(max_length=200)] = None,
    supplier_id: uuid.UUID | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
):
    items, total = catalog.search_products(
        session, workspace.id, q, supplier_id, limit=limit, offset=offset
    )
    return Page[ProductSummary](items=items, total=total, limit=limit, offset=offset)


@router.get(
    "/workspaces/{workspace_id}/products/{product_id}",
    response_model=ProductDetail,
    tags=["products"],
)
def product_detail(workspace: WorkspaceDep, product_id: uuid.UUID, session: SessionDep):
    product = catalog.get_product(session, workspace.id, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return ProductDetail(
        id=product.id,
        sku=product.sku,
        name=product.name,
        hs_code_declared=product.hs_code_declared,
        description=product.description,
        origin_country_recorded=product.origin_country_recorded,
        identifiers=product.identifiers,
        suppliers=[
            ProductSupplierLink(
                supplier_id=link.supplier_id,
                supplier_code=link.supplier.supplier_code,
                legal_name=link.supplier.legal_name,
                relation=link.relation,
            )
            for link in product.supplier_links
        ],
        source_record=product.source_record,
    )
