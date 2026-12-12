"""Workspace overview: what is in the workspace and what needs a person next.

Feeds the "Today" home screen. It only counts and sorts what is already stored;
it never decides anything. Each case gets one suggested next step, picked in the
order an analyst works through a case:

1. add_documents  - the case has no documents yet
2. review_fields  - document fields or name matches still wait for a person
3. analyse        - the case was never analysed (rules have not run)
4. review_flags   - open flags nobody has reviewed yet
5. waiting_for_info - every flag has a decision, but at least one open flag's latest
                    decision is "needs more information": the case waits for someone
                    else (usually the supplier). The report can still be exported.
6. report         - nothing waiting: the case can be exported for the file

It also picks one real conflict from the demo case for the home page intro
(`demo_snapshot`): the first question where sources disagree, and the open flag
that explains it. It only copies what the analysis already stored.
"""

import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models import (
    CaseEvent,
    Document,
    DocumentExtraction,
    EntityMatchCandidate,
    ImportBatch,
    InvestigationCase,
    OriginClaim,
    Product,
    RiskFlag,
    Supplier,
)
from app.i18n import DEFAULT_LOCALE, localized
from app.services import checklist, info_requests
from app.services.demo import SHOWCASE_CASE_TITLE

NEXT_STEPS = (
    "add_documents",
    "review_fields",
    "analyse",
    "review_flags",
    "waiting_for_info",
    "report",
)
# Steps where the analyst has nothing left to do on the case right now.
DONE_FOR_NOW = ("waiting_for_info", "report")
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2, "info": 3}

# Home page snapshot: the questions in the order the case page's "Who says what"
# grid shows them, and the rules that explain a disagreement on each one.
SNAPSHOT_QUESTIONS = (
    "declared_origin",
    "manufacturer",
    "manufacturing_country",
    "ship_from_country",
    "hq_country",
)
QUESTION_RULES: dict[str, tuple[str, ...]] = {
    "declared_origin": ("R002", "R003", "R010", "R011", "R008"),
    "manufacturer": ("R004",),
    "manufacturing_country": ("R011",),
    "ship_from_country": ("R008",),
}
SNAPSHOT_MAX_SOURCES = 4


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
    # Open flags whose latest decision is "needs more information" (waiting_for_info).
    waiting_flags: int = 0
    waiting_rules: list[str] = field(default_factory=list)
    waiting_since: datetime | None = None  # the oldest "needs_info" decision
    waiting_asked_at: datetime | None = None  # when the supplier was asked (D-057)
    supplier_id: uuid.UUID | None = None
    supplier_name: str | None = None  # who the case usually waits for


@dataclass
class Waiting:
    """Open flags a reviewer marked "needs more information", and since when."""

    flags: int = 0
    rules: list[str] = field(default_factory=list)
    since: datetime | None = None
    # When the supplier was asked (chase list, D-057): the oldest ask, and only when
    # every waiting flag was asked after its latest needs_info decision.
    asked_at: datetime | None = None


@dataclass
class DocumentTodo:
    id: uuid.UUID
    file_name: str
    pending_fields: int
    case_id: uuid.UUID | None


@dataclass
class SnapshotSource:
    """One source's answer to the snapshot question."""

    document_id: uuid.UUID | None  # None: your own records (master data)
    doc_type: str | None
    file_name: str | None
    value: str
    value_as_printed: str | None
    conflict: bool  # another source says something else


@dataclass
class SnapshotFlag:
    id: uuid.UUID
    rule_id: str
    severity: str
    title: str


@dataclass
class DemoSnapshot:
    """One real disagreement from the demo case, for the home page intro."""

    case_id: uuid.UUID
    question: str  # a claim type, e.g. "declared_origin"
    sources: list[SnapshotSource]
    flag: SnapshotFlag | None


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
    # One conflict from the demo case; None until the demo case is analysed.
    demo_snapshot: DemoSnapshot | None = None


def demo_snapshot(
    session: Session,
    case: InvestigationCase,
    open_flags: list[RiskFlag],
    locale: str = DEFAULT_LOCALE,
) -> DemoSnapshot | None:
    """The first question (in grid order) where the case's sources disagree.

    A source "disagrees" when the analysis stored a "contradicts" link on its
    statement. Documents come first (by file name), your records last. The flag
    is the most serious open flag of a rule about that question, if any.
    Returns None when nothing disagrees (or the case was never analysed).
    """
    claims = list(
        session.scalars(
            select(OriginClaim)
            .where(OriginClaim.case_id == case.id)
            .options(selectinload(OriginClaim.evidence), selectinload(OriginClaim.document))
        )
    )

    def contradicted(c: OriginClaim) -> bool:
        return any(ev.relation == "contradicts" for ev in c.evidence)

    for question in SNAPSHOT_QUESTIONS:
        rows = [c for c in claims if c.claim_type == question]
        if any(contradicted(c) for c in rows):
            break
    else:
        return None

    rows.sort(key=lambda c: (c.document is None, c.document.file_name if c.document else ""))
    sources = [
        SnapshotSource(
            document_id=c.document_id,
            doc_type=c.document.doc_type if c.document else None,
            file_name=c.document.file_name if c.document else None,
            value=c.value,
            value_as_printed=c.value_as_printed,
            conflict=contradicted(c),
        )
        for c in rows[:SNAPSHOT_MAX_SOURCES]
    ]
    rules = QUESTION_RULES.get(question, ())
    flag = min(
        (f for f in open_flags if f.rule_id in rules),
        key=lambda f: (SEVERITY_ORDER.get(f.severity, 9), rules.index(f.rule_id)),
        default=None,
    )
    return DemoSnapshot(
        case_id=case.id,
        question=question,
        sources=sources,
        flag=SnapshotFlag(
            id=flag.id,
            rule_id=flag.rule_id,
            severity=flag.severity,
            title=localized(flag.title, flag.title_msg, locale),
        )
        if flag
        else None,
    )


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


def waiting_for_info(session: Session, flag_rows: list[RiskFlag]) -> Waiting:
    """Which open flags wait for more information, and when the oldest request was made.

    "Since" is the time of each flag's latest "needs_info" decision; the case waits
    since the oldest of them. It only reads stored decisions; it never asks anyone.
    """
    waiting = [f for f in flag_rows if f.status == "open" and f.review_status == "needs_info"]
    if not waiting:
        return Waiting()
    decided = info_requests.latest_needs_info(session, [f.id for f in waiting])
    asks = [
        f.info_requested_at if info_requests.asked_since_decision(f, decided.get(f.id)) else None
        for f in waiting
    ]
    return Waiting(
        flags=len(waiting),
        rules=sorted({f.rule_id for f in waiting}),
        since=min(decided.values(), default=None),
        asked_at=None if None in asks else min(asks),
    )


def next_step(
    *,
    documents: int,
    pending_fields: int,
    pending_matches: int,
    analysed: bool,
    unreviewed_flags: int,
    waiting_flags: int = 0,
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
    if waiting_flags:
        return "waiting_for_info"
    return "report"


def build_overview(
    session: Session,
    workspace_id: uuid.UUID,
    on: date | None = None,
    locale: str = DEFAULT_LOCALE,
) -> Overview:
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
        open_flags = list(
            session.scalars(
                select(RiskFlag).where(RiskFlag.case_id == case.id, RiskFlag.status == "open")
            )
        )
        severities = [f.severity for f in open_flags]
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
        unreviewed = sum(f.review_status == "unreviewed" for f in open_flags)
        waiting = waiting_for_info(session, open_flags)
        if case.title == SHOWCASE_CASE_TITLE:
            out.demo_case_id = case.id
            out.demo_snapshot = demo_snapshot(session, case, open_flags, locale)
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
                    waiting_flags=waiting.flags,
                ),
                open_flags=len(open_flags),
                unreviewed_flags=unreviewed,
                pending_fields=pending_fields,
                pending_matches=pending_matches,
                top_severity=min(severities, key=SEVERITY_ORDER.__getitem__, default=None),
                period_start=case.period_start,
                period_end=case.period_end,
                waiting_flags=waiting.flags,
                waiting_rules=waiting.rules,
                waiting_since=waiting.since,
                waiting_asked_at=waiting.asked_at,
                supplier_id=case.supplier_id,
                supplier_name=case.supplier.legal_name if case.supplier else None,
            )
        )

    out.checklist = checklist.build_checklist(session, ws, on or date.today()).counts
    out.open_flags = sum(all_severities.values())
    out.flags_by_severity = dict(all_severities)
    # Work first (steps in workflow order), then the most serious flags, then title.
    out.cases_todo.sort(
        key=lambda c: (
            c.next_step in DONE_FOR_NOW,
            SEVERITY_ORDER.get(c.top_severity or "", 9),
            NEXT_STEPS.index(c.next_step),
            c.title,
        )
    )
    return out
