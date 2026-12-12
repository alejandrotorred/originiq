"""Document checklist (Stage 9.1) and chase list with email drafts (Stage 9.2), D-043.

The daily question this answers: "Which supplier documents are missing, expired or
about to expire, and who do I need to ask?"

How it works, in plain steps:

1. A person adds what they need: a `document_requirement` row (supplier, optionally
   one product, and a document type). The app never decides what is required.
2. For each requirement we look for documents of that type in cases about that
   supplier (and that product, when one is given). Today a document is linked to a
   supplier through its case; batch upload (9.3) will add more ways.
3. From the best document we read the "valid until" date that the extractor found,
   using the reviewer's correction when there is one (same rule as everywhere else:
   matching.effective_value). A rejected date is not used.
4. That gives one status per requirement (see `item_status`).
5. The chase list groups the missing / expired / due-soon items by supplier and
   writes an email draft from fixed templates, filled only with data already in
   the workspace. The person copies it into their own email. Nothing is sent.
6. Open flags a reviewer marked "needs more information" add one question each to
   their case supplier's email (services/info_requests.py, D-057). A supplier with
   only such questions still gets an entry.
"""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import (
    DOC_TYPES,
    AuditLog,
    Document,
    DocumentExtraction,
    DocumentRequirement,
    InvestigationCase,
    Product,
    Supplier,
)
from app.i18n import Msg
from app.services.info_requests import InfoRequest, mark_asked, open_requests
from app.services.matching import effective_value

# A document that expires within this many days is "due soon". 60 days is what small
# teams commonly use in their own spreadsheets (docs/07-daily-use-and-small-teams.md).
DUE_SOON_DAYS = 60

# Worst first: this is also the order of the checklist on screen.
STATUSES = ("expired", "missing", "due_soon", "no_end_date", "ok")
# The statuses worth asking the supplier about. "no_end_date" is not chased: the
# document may simply not expire, so a person looks at it first.
CHASE_STATUSES = ("expired", "missing", "due_soon")


class ChecklistProblem(ValueError):
    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code, self.status = code, status


# ---------------------------------------------------------------- status


def item_status(
    *, has_document: bool, valid_to: date | None, today: date, due_soon_days: int = DUE_SOON_DAYS
) -> str:
    """The state of one requirement on `today`.

    missing      no document of that type for that supplier (and product)
    no_end_date  a document exists but no readable "valid until" date
    expired      valid until a day before today
    due_soon     still valid, but ends within `due_soon_days` days (today included)
    ok           valid for longer than that
    """
    if not has_document:
        return "missing"
    if valid_to is None:
        return "no_end_date"
    if valid_to < today:
        return "expired"
    if (valid_to - today).days <= due_soon_days:
        return "due_soon"
    return "ok"


@dataclass
class DocDates:
    """The dates of one document that the checklist uses."""

    document: Document
    valid_to: date | None
    valid_to_checked: bool  # a person confirmed or corrected the date
    issued: date | None


def _iso(value: str | None) -> date | None:
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


def _first_date(extractions: list[DocumentExtraction], name: str) -> DocumentExtraction | None:
    """The first field with this name whose value is a usable date (page order)."""
    for e in sorted(extractions, key=lambda e: (e.page_number, e.span_start)):
        if e.field_name == name and _iso(effective_value(e)) is not None:
            return e
    return None


def doc_dates(document: Document) -> DocDates:
    valid_to = _first_date(document.extractions, "valid_to")
    issued = _first_date(document.extractions, "document_date")
    return DocDates(
        document=document,
        valid_to=_iso(effective_value(valid_to)) if valid_to else None,
        valid_to_checked=bool(valid_to and valid_to.review_status in {"confirmed", "corrected"}),
        issued=_iso(effective_value(issued)) if issued else None,
    )


def best_document(candidates: list[DocDates]) -> DocDates | None:
    """The document that covers the requirement best: the one valid the longest;
    if none has an end date, the most recently issued one."""
    if not candidates:
        return None
    return max(
        candidates,
        key=lambda d: (
            d.valid_to is not None,
            d.valid_to or date.min,
            d.issued or date.min,
            d.document.file_name,
        ),
    )


# ---------------------------------------------------------------- checklist


@dataclass
class ChecklistItem:
    id: uuid.UUID
    supplier_id: uuid.UUID
    supplier_code: str
    supplier_name: str
    product_id: uuid.UUID | None
    product_sku: str | None
    product_name: str | None
    doc_type: str
    note: str | None
    status: str
    document_id: uuid.UUID | None
    document_name: str | None
    case_id: uuid.UUID | None
    valid_to: date | None
    valid_to_checked: bool
    days_left: int | None  # negative once expired
    last_requested_at: datetime | None


@dataclass
class Checklist:
    on: date
    due_soon_days: int
    counts: dict[str, int] = field(default_factory=dict)
    items: list[ChecklistItem] = field(default_factory=list)


def _requirements(session: Session, workspace_id: uuid.UUID) -> list[DocumentRequirement]:
    return list(
        session.scalars(
            select(DocumentRequirement)
            .where(DocumentRequirement.workspace_id == workspace_id)
            .options(
                selectinload(DocumentRequirement.supplier),
                selectinload(DocumentRequirement.product),
            )
        )
    )


def _documents_by_supplier(
    session: Session, workspace_id: uuid.UUID
) -> dict[uuid.UUID, list[tuple[uuid.UUID | None, DocDates]]]:
    """supplier id -> [(product id of the case, document dates)] for documents in cases."""
    rows = session.execute(
        select(Document, InvestigationCase.supplier_id, InvestigationCase.product_id)
        .join(InvestigationCase, InvestigationCase.id == Document.case_id)
        .where(Document.workspace_id == workspace_id, InvestigationCase.supplier_id.is_not(None))
        .options(selectinload(Document.extractions))
    ).all()
    out: dict[uuid.UUID, list[tuple[uuid.UUID | None, DocDates]]] = {}
    for document, supplier_id, product_id in rows:
        out.setdefault(supplier_id, []).append((product_id, doc_dates(document)))
    return out


def build_checklist(
    session: Session, workspace_id: uuid.UUID, on: date, due_soon_days: int = DUE_SOON_DAYS
) -> Checklist:
    docs = _documents_by_supplier(session, workspace_id)
    out = Checklist(on=on, due_soon_days=due_soon_days, counts=dict.fromkeys(STATUSES, 0))
    for req in _requirements(session, workspace_id):
        candidates = [
            dates
            for product_id, dates in docs.get(req.supplier_id, [])
            if dates.document.doc_type == req.doc_type
            and (req.product_id is None or product_id == req.product_id)
        ]
        best = best_document(candidates)
        valid_to = best.valid_to if best else None
        status = item_status(
            has_document=best is not None, valid_to=valid_to, today=on, due_soon_days=due_soon_days
        )
        out.counts[status] += 1
        out.items.append(
            ChecklistItem(
                id=req.id,
                supplier_id=req.supplier_id,
                supplier_code=req.supplier.supplier_code,
                supplier_name=req.supplier.legal_name,
                product_id=req.product_id,
                product_sku=req.product.sku if req.product else None,
                product_name=req.product.name if req.product else None,
                doc_type=req.doc_type,
                note=req.note,
                status=status,
                document_id=best.document.id if best else None,
                document_name=best.document.file_name if best else None,
                case_id=best.document.case_id if best else None,
                valid_to=valid_to,
                valid_to_checked=bool(best and best.valid_to_checked),
                days_left=(valid_to - on).days if valid_to else None,
                last_requested_at=req.last_requested_at,
            )
        )
    out.items.sort(
        key=lambda i: (
            STATUSES.index(i.status),
            i.days_left if i.days_left is not None else 0,
            i.supplier_name.lower(),
            i.product_sku or "",
            i.doc_type,
        )
    )
    return out


# ---------------------------------------------------------------- changing the list


def _audit(session: Session, req: DocumentRequirement, actor: str, action: str, **values):
    session.add(
        AuditLog(
            workspace_id=req.workspace_id,
            actor=actor,
            action=action,
            entity_type="document_requirement",
            entity_id=req.id,
            after={
                "supplier_id": str(req.supplier_id),
                "product_id": str(req.product_id) if req.product_id else None,
                "doc_type": req.doc_type,
                **values,
            },
        )
    )


def add_requirement(
    session: Session,
    workspace_id: uuid.UUID,
    actor: str,
    *,
    supplier_id: uuid.UUID,
    product_id: uuid.UUID | None,
    doc_type: str,
    note: str | None = None,
) -> DocumentRequirement:
    if doc_type not in DOC_TYPES:
        raise ChecklistProblem("bad_doc_type", "Unknown document type.")
    supplier = session.get(Supplier, supplier_id)
    if supplier is None or supplier.workspace_id != workspace_id:
        raise ChecklistProblem("not_found", "Supplier not found in this workspace.", 404)
    if product_id is not None:
        product = session.get(Product, product_id)
        if product is None or product.workspace_id != workspace_id:
            raise ChecklistProblem("not_found", "Product not found in this workspace.", 404)
    duplicate = session.scalar(
        select(DocumentRequirement.id).where(
            DocumentRequirement.workspace_id == workspace_id,
            DocumentRequirement.supplier_id == supplier_id,
            DocumentRequirement.product_id.is_(None)
            if product_id is None
            else DocumentRequirement.product_id == product_id,
            DocumentRequirement.doc_type == doc_type,
        )
    )
    if duplicate is not None:
        raise ChecklistProblem("requirement_exists", "This document is already on the list.", 409)
    req = DocumentRequirement(
        workspace_id=workspace_id,
        supplier_id=supplier_id,
        product_id=product_id,
        doc_type=doc_type,
        note=(note or "").strip() or None,
        created_by=actor,
    )
    session.add(req)
    session.flush()
    _audit(session, req, actor, "requirement.add", note=req.note)
    session.commit()
    return req


def get_requirement(
    session: Session, workspace_id: uuid.UUID, requirement_id: uuid.UUID
) -> DocumentRequirement:
    req = session.get(DocumentRequirement, requirement_id)
    if req is None or req.workspace_id != workspace_id:
        raise ChecklistProblem("not_found", "Checklist item not found", 404)
    return req


def remove_requirement(
    session: Session, workspace_id: uuid.UUID, requirement_id: uuid.UUID, actor: str
) -> None:
    req = get_requirement(session, workspace_id, requirement_id)
    _audit(session, req, actor, "requirement.remove", note=req.note)
    session.delete(req)
    session.commit()


# ---------------------------------------------------------------- chase list (9.2)


@dataclass
class ChaseSupplier:
    supplier_id: uuid.UUID
    supplier_code: str
    supplier_name: str
    items: list[ChecklistItem]
    # When everything on this list was already asked for: the oldest of those asks.
    # None when at least one item (document or question) was never asked for.
    asked_at: datetime | None
    subject: str
    body: str
    # Questions from open "needs more information" flags (D-057).
    requests: list[InfoRequest] = field(default_factory=list)


def _reason(item: ChecklistItem) -> Msg:
    if item.status == "missing":
        return Msg("chase.reason.missing")
    return Msg(f"chase.reason.{item.status}", date=item.valid_to.isoformat())


def draft_email(
    supplier_name: str,
    items: list[ChecklistItem],
    locale: str,
    requests: list[InfoRequest] | None = None,
) -> tuple[str, str]:
    """(subject, body) asking one supplier for its missing / expiring documents, and
    for the information open "needs more information" flags wait for.

    Built from fixed templates and the workspace's own data only (supplier name,
    product code and name, document type, dates, values the rules stored), so it
    cannot invent anything. The signature stays a placeholder for the person to fill in.
    """
    requests = requests or []
    lines = []
    for item in items:
        what = Msg(f"doc.{item.doc_type}")
        if item.product_sku:
            product = f"{item.product_sku} {item.product_name or ''}".strip()
            lines.append(Msg("chase.line", doc=what, product=product, reason=_reason(item)))
        else:
            lines.append(Msg("chase.line_all", doc=what, reason=_reason(item)))
    parts = [Msg("chase.greeting", supplier=supplier_name).render(locale), ""]
    if lines:
        parts += [Msg("chase.intro").render(locale), ""]
        parts += [line.render(locale) for line in lines]
        parts += ["", Msg("chase.dates").render(locale), ""]
    if requests:
        parts += [Msg("chase.info_intro" if lines else "chase.intro_info").render(locale), ""]
        # The same question twice (e.g. two cases for one product) is asked once.
        parts += list(dict.fromkeys(r.line.render(locale) for r in requests))
        parts += [""]
    parts += [Msg("chase.thanks").render(locale), Msg("chase.signature").render(locale)]
    subject = "chase.subject" if lines else "chase.subject_info"
    return Msg(subject, supplier=supplier_name).render(locale), "\n".join(parts)


def build_chase_list(
    session: Session,
    workspace_id: uuid.UUID,
    on: date,
    locale: str,
    due_soon_days: int = DUE_SOON_DAYS,
) -> list[ChaseSupplier]:
    """One entry per supplier with something to ask for. Suppliers never asked come
    first; then the ones asked longest ago."""
    checklist = build_checklist(session, workspace_id, on, due_soon_days)
    groups: dict[uuid.UUID, list[ChecklistItem]] = {}
    for item in checklist.items:
        if item.status in CHASE_STATUSES:
            groups.setdefault(item.supplier_id, []).append(item)
    questions: dict[uuid.UUID, list[InfoRequest]] = {}
    for req in open_requests(session, workspace_id):
        questions.setdefault(req.supplier_id, []).append(req)
    suppliers = {
        s.id: s
        for s in session.scalars(
            select(Supplier).where(Supplier.id.in_(set(groups) | set(questions)))
        )
    }
    out = []
    for supplier_id, supplier in suppliers.items():
        items = groups.get(supplier_id, [])
        requests = questions.get(supplier_id, [])
        asks = [i.last_requested_at for i in items] + [r.asked_at for r in requests]
        subject, body = draft_email(supplier.legal_name, items, locale, requests)
        out.append(
            ChaseSupplier(
                supplier_id=supplier_id,
                supplier_code=supplier.supplier_code,
                supplier_name=supplier.legal_name,
                items=items,
                asked_at=None if None in asks else min(asks),
                subject=subject,
                body=body,
                requests=requests,
            )
        )
    epoch = datetime.min.replace(tzinfo=UTC)
    out.sort(key=lambda s: (s.asked_at is not None, s.asked_at or epoch, s.supplier_name.lower()))
    return out


def mark_requested(
    session: Session,
    workspace_id: uuid.UUID,
    supplier_id: uuid.UUID,
    actor: str,
    on: date,
    due_soon_days: int = DUE_SOON_DAYS,
) -> int:
    """Record that the person asked this supplier for everything on its chase list:
    the documents and the questions from "needs more information" flags (D-057).

    The person sends the email themselves; this only notes the date, so tomorrow's
    list shows "asked on ..." instead of suggesting the same email again.
    Returns how many checklist items and flags were marked.
    """
    supplier = session.get(Supplier, supplier_id)
    if supplier is None or supplier.workspace_id != workspace_id:
        raise ChecklistProblem("not_found", "Supplier not found in this workspace.", 404)
    checklist = build_checklist(session, workspace_id, on, due_soon_days)
    ids = [
        i.id for i in checklist.items if i.supplier_id == supplier_id and i.status in CHASE_STATUSES
    ]
    questions = open_requests(session, workspace_id, supplier_id)
    if not ids and not questions:
        raise ChecklistProblem("nothing_to_request", "There is nothing to ask this supplier for.")
    now = datetime.now(UTC)
    for req in session.scalars(select(DocumentRequirement).where(DocumentRequirement.id.in_(ids))):
        req.last_requested_at, req.last_requested_by = now, actor
        _audit(session, req, actor, "requirement.requested", requested_at=now.isoformat())
    flags = mark_asked(session, questions, actor, now)
    session.commit()
    return len(ids) + flags
