"""Investigation cases: create, attach documents, analyse (matches + claims).

A case is one question: "is the origin claim for this product from this supplier
supported?" Its documents, match candidates and claims all hang off the case.
"""

import uuid
from dataclasses import asdict
from datetime import UTC, date, datetime

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import (
    AuditLog,
    CaseEvent,
    Document,
    InvestigationCase,
    Product,
    ReviewDecision,
    Supplier,
)
from app.services import claims, flags, matching


class CaseProblem(ValueError):
    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code, self.status = code, status


def list_cases(
    session: Session, workspace_id: uuid.UUID, include_archived: bool = False
) -> list[InvestigationCase]:
    query = (
        select(InvestigationCase)
        .where(InvestigationCase.workspace_id == workspace_id)
        .order_by(InvestigationCase.title)
    )
    if not include_archived:
        query = query.where(InvestigationCase.archived_at.is_(None))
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


def _audit(
    session: Session,
    case: InvestigationCase,
    actor: str,
    action: str,
    after: dict | None,
    before: dict | None = None,
):
    session.add(
        AuditLog(
            workspace_id=case.workspace_id,
            actor=actor,
            action=action,
            entity_type="investigation_case",
            entity_id=case.id,
            before=before,
            after=after,
        )
    )


def check_period(start: date | None, end: date | None) -> None:
    """A period is both dates or neither, and it may not end before it starts (D-054)."""
    if (start is None) != (end is None):
        raise CaseProblem("period_incomplete", "A period needs both a start and an end date.")
    if start and end and end < start:
        raise CaseProblem("period_order", "The period cannot end before it starts.")


def _period(case: InvestigationCase) -> dict:
    return {
        "period_start": case.period_start.isoformat() if case.period_start else None,
        "period_end": case.period_end.isoformat() if case.period_end else None,
    }


def create_case(
    session: Session,
    workspace_id: uuid.UUID,
    title: str,
    actor: str,
    supplier_id: uuid.UUID | None = None,
    product_id: uuid.UUID | None = None,
    check_date: date | None = None,
    jurisdiction: str | None = None,
    period_start: date | None = None,
    period_end: date | None = None,
) -> InvestigationCase:
    check_period(period_start, period_end)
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
        period_start=period_start,
        period_end=period_end,
    )
    session.add(case)
    session.flush()
    _event(session, case, "case.created", actor=actor)
    _audit(session, case, actor, "case.create", {"title": case.title, **_period(case)})
    session.commit()
    return case


def set_period(
    session: Session,
    case: InvestigationCase,
    start: date | None,
    end: date | None,
    actor: str,
) -> InvestigationCase:
    """Set, change or clear the case period. Audited with before and after (D-054)."""
    check_period(start, end)
    if (case.period_start, case.period_end) == (start, end):
        return case
    before = _period(case)
    case.period_start, case.period_end = start, end
    _event(session, case, "case.period_set", actor=actor, **_period(case))
    _audit(session, case, actor, "case.set_period", _period(case), before=before)
    session.commit()
    return case


def archive_case(session: Session, case: InvestigationCase, actor: str) -> InvestigationCase:
    """Hide a case from Today and the Cases list. Nothing inside it changes (D-055)."""
    if case.archived_at is not None:
        return case
    case.archived_at, case.archived_by = datetime.now(UTC), actor
    _event(session, case, "case.archived", actor=actor)
    _audit(session, case, actor, "case.archive", {"archived": True}, before={"archived": False})
    session.commit()
    return case


def restore_case(session: Session, case: InvestigationCase, actor: str) -> InvestigationCase:
    if case.archived_at is None:
        return case
    case.archived_at, case.archived_by = None, None
    _event(session, case, "case.restored", actor=actor)
    _audit(session, case, actor, "case.restore", {"archived": False}, before={"archived": True})
    session.commit()
    return case


def decision_count(session: Session, case: InvestigationCase) -> int:
    """Review decisions of any kind on the case: flags and the analyst's conclusion."""
    return session.scalar(
        select(func.count(ReviewDecision.id)).where(ReviewDecision.case_id == case.id)
    )


def delete_case(session: Session, case: InvestigationCase, actor: str) -> None:
    """Delete a case nobody has decided anything on (D-055).

    A case with decisions is a record: it can only be archived. Documents are
    detached and stay in Documents; events, matches, claims, flags and summaries go
    with the case (ON DELETE CASCADE). The audit entry keeps what the case was.
    """
    has_decisions = CaseProblem(
        "case_has_decisions",
        "This case has review decisions, so it cannot be deleted. Archive it instead.",
        409,
    )
    if decision_count(session, case):
        raise has_decisions
    documents = case_documents(session, case)
    snapshot = {
        "title": case.title,
        "supplier_code": case.supplier.supplier_code if case.supplier else None,
        "product_sku": case.product.sku if case.product else None,
        **_period(case),
        "documents_detached": [str(d.id) for d in documents],
    }
    session.execute(update(Document).where(Document.case_id == case.id).values(case_id=None))
    _audit(session, case, actor, "case.delete", None, before=snapshot)
    session.delete(case)
    try:
        session.commit()
    except IntegrityError:
        # A decision was written after the check above: the database's RESTRICT
        # foreign key refused the delete, so nothing changed (no detach, no audit row).
        session.rollback()
        raise has_decisions from None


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
