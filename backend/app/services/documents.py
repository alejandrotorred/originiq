"""Document workflow: upload a PDF -> store it by hash -> page text -> extracted fields.

Also the reviewer step: confirm, correct or reject one extracted field (audited).

Provenance: every extracted field keeps its page number and character span, so the
screen can show the exact text it came from. The machine's value is never
overwritten; a correction is stored next to it.
"""

import hashlib
import os
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import AuditLog, Document, DocumentExtraction, DocumentPage
from app.services.claims import statement_kind
from app.services.doc_extract import (
    EXTRACTOR_VERSION,
    detect_doc_type,
    extract_fields,
    normalize_correction,
)
from app.services.pdf_text import check_pdf_bytes, read_pdf_text

PDF_MIME = "application/pdf"
ReviewAction = Literal["confirm", "correct", "reject"]


class DocumentProblem(ValueError):
    """A problem the user can fix (shown as a 4xx). `code` is machine-readable."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def list_documents(session: Session, workspace_id: uuid.UUID) -> list[Document]:
    query = (
        select(Document)
        .where(Document.workspace_id == workspace_id)
        .order_by(Document.created_at.desc(), Document.file_name)
    )
    return list(session.scalars(query))


def get_document(session: Session, workspace_id: uuid.UUID, doc_id: uuid.UUID) -> Document | None:
    document = session.get(Document, doc_id)
    if document is None or document.workspace_id != workspace_id:
        return None
    return document


def get_extraction(
    session: Session, workspace_id: uuid.UUID, extraction_id: uuid.UUID
) -> DocumentExtraction | None:
    extraction = session.get(DocumentExtraction, extraction_id)
    if extraction is None or extraction.document.workspace_id != workspace_id:
        return None
    return extraction


def _find_by_hash(session: Session, workspace_id: uuid.UUID, sha256: str) -> Document | None:
    return session.scalar(
        select(Document).where(Document.workspace_id == workspace_id, Document.sha256 == sha256)
    )


def _save_file(upload_dir: Path, relative: str, data: bytes) -> None:
    """Write the file under its hash. Same hash = same bytes, so an existing file is kept.

    Written to a temporary name first and then renamed, so a crash never leaves a
    half-written file under the final name.
    """
    target = upload_dir / relative
    if target.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(f".{uuid.uuid4().hex}.tmp")
    temp.write_bytes(data)
    os.replace(temp, target)


def upload_document(
    session: Session,
    workspace_id: uuid.UUID,
    file_name: str,
    data: bytes,
    actor: str,
    upload_dir: Path,
    doc_type: str | None = None,
) -> tuple[Document, bool]:
    """Store a PDF and extract its text and fields. Returns (document, created).

    Uploading the same file again (same SHA-256) returns the existing document
    instead of storing a second copy.
    """
    check_pdf_bytes(data)  # cheap checks before hashing or parsing (raises PdfError)
    sha256 = hashlib.sha256(data).hexdigest()
    existing = _find_by_hash(session, workspace_id, sha256)
    if existing is not None:
        return existing, False

    text = read_pdf_text(data)  # raises PdfError
    detected = detect_doc_type(text.pages[0])
    # The file name the user gave is only stored for display. The path on disk is
    # built from ids and the hash, so a name like "../../x" can never escape.
    relative = f"{workspace_id}/{sha256}.pdf"
    document = Document(
        workspace_id=workspace_id,
        file_name=file_name[:255] or "upload.pdf",
        doc_type=doc_type or detected,
        doc_type_source="user" if doc_type else "detected",
        status="extracted" if text.has_text else "no_text",
        sha256=sha256,
        mime=PDF_MIME,
        size_bytes=len(data),
        page_count=len(text.pages),
        storage_path=relative,
        extractor_version=EXTRACTOR_VERSION,
        uploaded_by=actor,
    )
    for number, page_text in enumerate(text.pages, start=1):
        document.pages.append(DocumentPage(page_number=number, text=page_text))
    for found in extract_fields(text.pages):
        document.extractions.append(
            DocumentExtraction(
                field_name=found.field_name,
                raw_value=found.raw_value,
                normalized_value=found.normalized_value,
                details=found.details,
                page_number=found.page_number,
                span_start=found.span_start,
                span_end=found.span_end,
                method="rule",
                extractor=found.extractor,
                confidence=found.confidence,
                confidence_reason=str(found.confidence_reason),
                confidence_reason_msg=found.confidence_reason.to_json(),
                review_status="pending",
            )
        )
    session.add(document)
    session.flush()  # gives document.id for the audit entry
    session.add(
        AuditLog(
            workspace_id=workspace_id,
            actor=actor,
            action="document.upload",
            entity_type="document",
            entity_id=document.id,
            after={
                "file_name": document.file_name,
                "sha256": sha256,
                "doc_type": document.doc_type,
                "pages": document.page_count,
                "fields": len(document.extractions),
            },
        )
    )
    try:
        session.commit()
    except IntegrityError:
        # The same file was uploaded at the same moment by another request.
        session.rollback()
        existing = _find_by_hash(session, workspace_id, sha256)
        if existing is None:
            raise
        return existing, False
    # Save the file only after the database rows exist; an orphan row is worse than
    # an orphan file, and the file name (hash) makes a retry write the same bytes.
    _save_file(upload_dir, relative, data)
    return document, True


def file_path(document: Document, upload_dir: Path) -> Path | None:
    path = (upload_dir / document.storage_path).resolve()
    # Defence in depth: the stored path must stay inside the upload folder.
    if not path.is_relative_to(upload_dir.resolve()) or not path.is_file():
        return None
    return path


def _review_state(extraction: DocumentExtraction) -> dict[str, str | None]:
    return {
        "review_status": extraction.review_status,
        "corrected_value": extraction.corrected_value,
        "review_note": extraction.review_note,
    }


def review_extraction(
    session: Session,
    extraction: DocumentExtraction,
    action: ReviewAction,
    actor: str,
    value: str | None = None,
    note: str | None = None,
) -> DocumentExtraction:
    """Record a reviewer's decision on one field. Can be changed later; every change is audited."""
    before = _review_state(extraction)
    if action == "confirm" and extraction.normalized_value is None:
        # e.g. "P.R. China" was not understood: confirming would store no usable value.
        raise DocumentProblem(
            "needs_correction", "This value was not understood. Correct it instead of confirming."
        )
    if action == "correct":
        if value is None:
            raise DocumentProblem("value_required", "A correction needs a value.")
        extraction.corrected_value = normalize_correction(
            extraction.field_name, value, preferential=statement_kind(extraction) == "preferential"
        )
        extraction.review_status = "corrected"
    else:
        extraction.corrected_value = None
        extraction.review_status = "confirmed" if action == "confirm" else "rejected"
    extraction.review_note = note or None
    extraction.reviewed_by = actor
    extraction.reviewed_at = datetime.now(UTC)
    session.add(
        AuditLog(
            workspace_id=extraction.document.workspace_id,
            actor=actor,
            action=f"extraction.{action}",
            entity_type="document_extraction",
            entity_id=extraction.id,
            before=before,
            after=_review_state(extraction),
        )
    )
    session.commit()
    return extraction
