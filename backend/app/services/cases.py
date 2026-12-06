"""Investigation cases: create, attach documents, analyse (matches + claims).

A case is one question: "is the origin claim for this product from this supplier
supported?" Its documents, match candidates and claims all hang off the case.
"""

import uuid
from dataclasses import asdict
from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    AuditLog,
    CaseEvent,
    Document,
    InvestigationCase,
    Product,
    Supplier,
)
from app.services import claims, flags, matching


class CaseProblem(ValueError):
    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code, self.status = code, status


def list_cases(session: Session, workspace_id: uuid.UUID) -> list[InvestigationCase]:
    query = (
        select(InvestigationCase)
        .where(InvestigationCase.workspace_id == workspace_id)
        .order_by(InvestigationCase.title)
    )
    return list(session.scalars(query))


def get_case(
    session: Session, workspace_id: uuid.UUID, case_id: uuid.UUID
) -> InvestigationCase | None:
    case = session.get(InvestigationCase, case_id)
    if case is None or case.workspace_id != workspace_id:
        return None
    return case


def _in_workspace(session: Session, model, entity_id: uuid.UUID | None, workspace_id, what: str):
    if entity_id is None:
        return None
    entity = session.get(model, entity_id)
    if entity is None or entity.workspace_id != workspace_id:
        raise CaseProblem("not_found", f"{what} not found in this workspace.", 404)
    return entity


def _event(session: Session, case: InvestigationCase, type_: str, **payload) -> None:
    # Timestamp set here, not by the database: now() is fixed for a whole transaction,
    # and "was the summary written after the last analysis?" must still be right then.
    session.add(
        CaseEvent(case_id=case.id, type=type_, payload=payload, created_at=datetime.now(UTC))
    )


def _audit(session: Session, case: InvestigationCase, actor: str, action: str, after: dict):
    session.add(
        AuditLog(
            workspace_id=case.workspace_id,
            actor=actor,
            action=action,
            entity_type="investigation_case",
            entity_id=case.id,
            after=after,
        )
    )


def create_case(
    session: Session,
    workspace_id: uuid.UUID,
    title: str,
    actor: str,
    supplier_id: uuid.UUID | None = None,
    product_id: uuid.UUID | None = None,
    check_date: date | None = None,
    jurisdiction: str | None = None,
) -> InvestigationCase:
    _in_workspace(session, Supplier, supplier_id, workspace_id, "Supplier")
    _in_workspace(session, Product, product_id, workspace_id, "Product")
    case = InvestigationCase(
        workspace_id=workspace_id,
        title=title.strip(),
        status="open",
        supplier_id=supplier_id,
        product_id=product_id,
        check_date=check_date,
        jurisdiction=jurisdiction,
    )
    session.add(case)
    session.flush()
    _event(session, case, "case.created", actor=actor)
    _audit(session, case, actor, "case.create", {"title": case.title})
    session.commit()
    return case


def case_documents(session: Session, case: InvestigationCase) -> list[Document]:
    query = select(Document).where(Document.case_id == case.id).order_by(Document.file_name)
    return list(session.scalars(query))


def attach_document(
    session: Session, case: InvestigationCase, document_id: uuid.UUID, actor: str
) -> Document:
    document = _in_workspace(session, Document, document_id, case.workspace_id, "Document")
    if document.case_id == case.id:
        return document
    if document.case_id is not None:
        raise CaseProblem(
            "already_in_case", "This document belongs to another case. Detach it there first.", 409
        )
    document.case_id = case.id
    _event(session, case, "document.attached", document_id=str(document.id), actor=actor)
    _audit(session, case, actor, "case.attach_document", {"document_id": str(document.id)})
    session.commit()
    return document


def detach_document(
    session: Session, case: InvestigationCase, document_id: uuid.UUID, actor: str
) -> None:
    document = _in_workspace(session, Document, document_id, case.workspace_id, "Document")
    if document.case_id != case.id:
        raise CaseProblem("not_in_case", "This document is not attached to this case.", 404)
    document.case_id = None
    _event(session, case, "document.detached", document_id=str(document.id), actor=actor)
    _audit(session, case, actor, "case.detach_document", {"document_id": str(document.id)})
    session.commit()


def analyze(session: Session, case: InvestigationCase, actor: str) -> dict:
    """Find match candidates, rebuild claims and evidence, then run the rules.

    Order matters: confirmed exact-identifier matches are known when claims are built,
    and the rules read the fresh claims.
    """
    new_candidates = matching.generate_candidates(session, case)
    built = claims.build_claims(session, case)
    flag_counts = flags.refresh_flags(session, case)
    summary = {"new_candidates": new_candidates, **asdict(built), "flags": flag_counts}
    _event(
        session,
        case,
        "case.analyzed",
        actor=actor,
        claims=built.claims,
        contradictions=built.contradictions,
        new_candidates=new_candidates,
        open_flags=flag_counts["open"],
    )
    session.commit()
    return summary


def last_analyzed(session: Session, case: InvestigationCase):
    return session.scalar(
        select(CaseEvent.created_at)
        .where(CaseEvent.case_id == case.id, CaseEvent.type == "case.analyzed")
        .order_by(CaseEvent.created_at.desc())
        .limit(1)
    )
