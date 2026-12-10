"""Workspace overview: what is in the workspace and what needs a person next.

Feeds the "Today" home screen. It only counts and sorts what is already stored;
it never decides anything. Each case gets one suggested next step, picked in the
order an analyst works through a case:

1. add_documents  - the case has no documents yet
2. review_fields  - document fields or name matches still wait for a person
3. analyse        - the case was never analysed (rules have not run)
4. review_flags   - open flags nobody has reviewed yet
5. report         - nothing waiting: the case can be exported for the file
"""

import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    CaseEvent,
    Document,
    DocumentExtraction,
    EntityMatchCandidate,
    ImportBatch,
    InvestigationCase,
    Product,
    RiskFlag,
    Supplier,
)
from app.services import checklist
from app.services.demo import SHOWCASE_CASE_TITLE

NEXT_STEPS = ("add_documents", "review_fields", "analyse", "review_flags", "report")
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2, "info": 3}


@dataclass
class CaseTodo:
    id: uuid.UUID
    title: str
    next_step: str
    open_flags: int
    unreviewed_flags: int
    pending_fields: int
    pending_matches: int
    top_severity: str | None
    period_start: date | None = None
    period_end: date | None = None


@dataclass
class DocumentTodo:
    id: uuid.UUID
    file_name: str
    pending_fields: int
    case_id: uuid.UUID | None


@dataclass
class Overview:
    suppliers: int = 0
    products: int = 0
    imports: int = 0
    documents: int = 0
    cases: int = 0
    open_flags: int = 0
    flags_by_severity: dict[str, int] = field(default_factory=dict)
    fields_to_review: int = 0
    cases_todo: list[CaseTodo] = field(default_factory=list)
    documents_todo: list[DocumentTodo] = field(default_factory=list)
    # Document checklist counts by status (Stage 9.1): expired, missing, due_soon, ...
    checklist: dict[str, int] = field(default_factory=dict)
    # The demo case the home page offers to open; None when it is not loaded.
    demo_case_id: uuid.UUID | None = None


def _count(session: Session, query) -> int:
    return session.scalar(select(func.count()).select_from(query.subquery())) or 0


def _pending_fields_by_document(session: Session, workspace_id: uuid.UUID) -> dict[uuid.UUID, int]:
    rows = session.execute(
        select(DocumentExtraction.document_id, func.count())
        .join(Document, Document.id == DocumentExtraction.document_id)
        .where(Document.workspace_id == workspace_id, DocumentExtraction.review_status == "pending")
        .group_by(DocumentExtraction.document_id)
    ).all()
    return {doc_id: n for doc_id, n in rows}


def next_step(
    *,
    documents: int,
    pending_fields: int,
    pending_matches: int,
    analysed: bool,
    unreviewed_flags: int,
) -> str:
    """The one thing a person should do next on a case (see the module docstring)."""
    if documents == 0:
        return "add_documents"
    if pending_fields or pending_matches:
        return "review_fields"
    if not analysed:
        return "analyse"
    if unreviewed_flags:
        return "review_flags"
    return "report"


def build_overview(session: Session, workspace_id: uuid.UUID, on: date | None = None) -> Overview:
    ws = workspace_id
    out = Overview(
        suppliers=_count(session, select(Supplier.id).where(Supplier.workspace_id == ws)),
        products=_count(session, select(Product.id).where(Product.workspace_id == ws)),
        imports=_count(
            session,
            select(ImportBatch.id).where(
                ImportBatch.workspace_id == ws, ImportBatch.committed_at.is_not(None)
            ),
        ),
    )

    # Archived cases and their documents stay off Today (D-055).
    cases = list(
        session.scalars(
            select(InvestigationCase)
            .where(InvestigationCase.workspace_id == ws, InvestigationCase.archived_at.is_(None))
            .order_by(InvestigationCase.title)
        )
    )
    archived_ids = set(
        session.scalars(
            select(InvestigationCase.id).where(
                InvestigationCase.workspace_id == ws, InvestigationCase.archived_at.is_not(None)
            )
        )
    )
    all_documents = list(
        session.scalars(
            select(Document).where(Document.workspace_id == ws).order_by(Document.file_name)
        )
    )
    documents = [d for d in all_documents if d.case_id not in archived_ids]
    pending_by_doc = _pending_fields_by_document(session, ws)
    out.documents = len(all_documents)  # the Documents screen still lists them all
    out.fields_to_review = sum(pending_by_doc.get(d.id, 0) for d in documents)
    out.documents_todo = [
        DocumentTodo(d.id, d.file_name, pending_by_doc[d.id], d.case_id)
        for d in documents
        if pending_by_doc.get(d.id)
    ]

    all_severities: Counter[str] = Counter()
    out.cases = len(cases)
    for case in cases:
        case_docs = [d for d in documents if d.case_id == case.id]
        open_flags = session.execute(
            select(RiskFlag.severity, RiskFlag.review_status).where(
                RiskFlag.case_id == case.id, RiskFlag.status == "open"
            )
        ).all()
        severities = [sev for sev, _ in open_flags]
        all_severities.update(severities)
        pending_matches = _count(
            session,
            select(EntityMatchCandidate.id).where(
                EntityMatchCandidate.case_id == case.id, EntityMatchCandidate.status == "pending"
            ),
        )
        analysed = (
            _count(
                session,
                select(CaseEvent.id).where(
                    CaseEvent.case_id == case.id, CaseEvent.type == "case.analyzed"
                ),
            )
            > 0
        )
        pending_fields = sum(pending_by_doc.get(d.id, 0) for d in case_docs)
        unreviewed = sum(status == "unreviewed" for _, status in open_flags)
        if case.title == SHOWCASE_CASE_TITLE:
            out.demo_case_id = case.id
        out.cases_todo.append(
            CaseTodo(
                id=case.id,
                title=case.title,
                next_step=next_step(
                    documents=len(case_docs),
                    pending_fields=pending_fields,
                    pending_matches=pending_matches,
                    analysed=analysed,
                    unreviewed_flags=unreviewed,
                ),
                open_flags=len(open_flags),
                unreviewed_flags=unreviewed,
                pending_fields=pending_fields,
                pending_matches=pending_matches,
                top_severity=min(severities, key=SEVERITY_ORDER.__getitem__, default=None),
                period_start=case.period_start,
                period_end=case.period_end,
            )
        )

    out.checklist = checklist.build_checklist(session, ws, on or date.today()).counts
    out.open_flags = sum(all_severities.values())
    out.flags_by_severity = dict(all_severities)
    # Work first (steps in workflow order), then the most serious flags, then title.
    out.cases_todo.sort(
        key=lambda c: (
            c.next_step == "report",
            SEVERITY_ORDER.get(c.top_severity or "", 9),
            NEXT_STEPS.index(c.next_step),
            c.title,
        )
    )
    return out
