"""Routes for documents (PDF upload, page text, extracted fields) and field review.

Routes stay thin: check input, call app/services/documents.py, shape the response.
Every path includes the workspace id, and every lookup checks it (D-014).
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse

from app.api.deps import ActorDep, LocaleDep, SessionDep, WorkspaceDep
from app.config import get_settings
from app.db.models import Document, DocumentExtraction, InvestigationCase
from app.i18n import DEFAULT_LOCALE, localized
from app.schemas.documents import (
    DocType,
    DocumentDetail,
    DocumentSummary,
    ExtractionOut,
    PageOut,
    ReviewIn,
)
from app.services import documents
from app.services.doc_extract import LOW_CONFIDENCE_BELOW
from app.services.pdf_text import MAX_PDF_BYTES

router = APIRouter(tags=["documents"])


def extraction_out(e: DocumentExtraction, locale: str = DEFAULT_LOCALE) -> ExtractionOut:
    return ExtractionOut(
        id=e.id,
        field_name=e.field_name,
        raw_value=e.raw_value,
        normalized_value=e.normalized_value,
        corrected_value=e.corrected_value,
        value=e.corrected_value if e.review_status == "corrected" else e.normalized_value,
        details=e.details,
        page_number=e.page_number,
        span_start=e.span_start,
        span_end=e.span_end,
        method=e.method,
        extractor=e.extractor,
        confidence=e.confidence,
        confidence_reason=localized(e.confidence_reason, e.confidence_reason_msg, locale),
        low_confidence=e.confidence < LOW_CONFIDENCE_BELOW,
        review_status=e.review_status,
        review_note=e.review_note,
        reviewed_by=e.reviewed_by,
        reviewed_at=e.reviewed_at,
    )


def summary_fields(d: Document) -> dict:
    return {
        "id": d.id,
        "file_name": d.file_name,
        "doc_type": d.doc_type,
        "doc_type_source": d.doc_type_source,
        "status": d.status,
        "page_count": d.page_count,
        "size_bytes": d.size_bytes,
        "sha256": d.sha256,
        "created_at": d.created_at,
        "field_count": len(d.extractions),
        "pending_count": sum(e.review_status == "pending" for e in d.extractions),
        "low_confidence_count": sum(
            e.confidence < LOW_CONFIDENCE_BELOW and e.review_status == "pending"
            for e in d.extractions
        ),
        "case_id": d.case_id,
    }


def detail_out(
    d: Document, locale: str = DEFAULT_LOCALE, case_title: str | None = None
) -> DocumentDetail:
    return DocumentDetail(
        **summary_fields(d),
        case_title=case_title,
        extractor_version=d.extractor_version,
        uploaded_by=d.uploaded_by,
        pages=[PageOut.model_validate(p) for p in d.pages],
        extractions=[extraction_out(e, locale) for e in d.extractions],
    )


def get_doc(workspace: WorkspaceDep, document_id: uuid.UUID, session: SessionDep) -> Document:
    document = documents.get_document(session, workspace.id, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


@router.post(
    "/workspaces/{workspace_id}/documents",
    response_model=DocumentDetail,
    status_code=201,
    responses={200: {"description": "This file was already uploaded; existing document returned"}},
)
async def upload_document(
    workspace: WorkspaceDep,
    session: SessionDep,
    actor: ActorDep,
    response: Response,
    file: Annotated[UploadFile, File()],
    locale: LocaleDep,
    doc_type: Annotated[DocType | None, Form()] = None,
):
    data = await file.read(MAX_PDF_BYTES + 1)  # read at most one byte over the limit
    # Parsing a PDF is slow, blocking work: run it in a worker thread so this async
    # route does not freeze the server for other requests meanwhile.
    document, created = await run_in_threadpool(
        documents.upload_document,
        session,
        workspace.id,
        file.filename or "upload.pdf",
        data,
        actor,
        get_settings().upload_dir,
        doc_type,
    )
    if not created:
        response.status_code = 200
    return detail_out(document, locale)


@router.get("/workspaces/{workspace_id}/documents", response_model=list[DocumentSummary])
def list_documents(workspace: WorkspaceDep, session: SessionDep):
    return [
        DocumentSummary(**summary_fields(d))
        for d in documents.list_documents(session, workspace.id)
    ]


@router.get("/workspaces/{workspace_id}/documents/{document_id}", response_model=DocumentDetail)
def document_detail(
    workspace: WorkspaceDep, document_id: uuid.UUID, session: SessionDep, locale: LocaleDep
):
    document = get_doc(workspace, document_id, session)
    # The review screen names the case in its breadcrumbs ("Cases / Case 2 / file.pdf").
    case = session.get(InvestigationCase, document.case_id) if document.case_id else None
    return detail_out(document, locale, case.title if case else None)


@router.get("/workspaces/{workspace_id}/documents/{document_id}/file")
def document_file(workspace: WorkspaceDep, document_id: uuid.UUID, session: SessionDep):
    document = get_doc(workspace, document_id, session)
    path = documents.file_path(document, get_settings().upload_dir)
    if path is None:
        raise HTTPException(status_code=404, detail="The stored file is missing")
    # Sent as a download (not shown inline) and never content-sniffed by the browser.
    return FileResponse(
        path,
        media_type=documents.PDF_MIME,
        filename=document.file_name,
        content_disposition_type="attachment",
        headers={"X-Content-Type-Options": "nosniff"},
    )


@router.patch(
    "/workspaces/{workspace_id}/extractions/{extraction_id}", response_model=ExtractionOut
)
def review_extraction(
    workspace: WorkspaceDep,
    extraction_id: uuid.UUID,
    body: ReviewIn,
    session: SessionDep,
    actor: ActorDep,
    locale: LocaleDep,
):
    extraction = documents.get_extraction(session, workspace.id, extraction_id)
    if extraction is None:
        raise HTTPException(status_code=404, detail="Extracted field not found")
    updated = documents.review_extraction(
        session, extraction, body.action, actor, value=body.value, note=body.note
    )
    return extraction_out(updated, locale)
