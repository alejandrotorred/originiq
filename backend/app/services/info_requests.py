"""Questions for the supplier from open "needs more information" flags (D-057).

When a reviewer marks a flag "needs more information", the case usually waits for the
supplier (D-056). This module turns each such flag into one line of the supplier's
chase email, and records when the person says they asked.

How it works, in plain steps:

1. Find the open flags whose latest decision is "needs_info", in cases that are not
   archived and have a supplier. The case's supplier is the one asked.
2. Write one line per flag from a fixed template for its rule (messages "req.R001" to
   "req.R011"), filled only with values the rule stored on the flag (`flag.inputs`),
   the flag's document name and the case's product. Nothing is invented, and the
   reviewer's note is never copied: notes are internal.
3. "Mark as asked" on the chase list sets `info_requested_at` / `_by` on each flag and
   writes an audit entry and a case event. An ask counts only if it is newer than the
   flag's latest "needs_info" decision: a new "needs info" decision means a new question.

The app never sends anything; the person copies the email.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import AuditLog, CaseEvent, Document, InvestigationCase, RiskFlag
from app.i18n import Msg
from app.services import flags as flags_service


@dataclass
class InfoRequest:
    flag_id: uuid.UUID
    case_id: uuid.UUID
    case_title: str
    supplier_id: uuid.UUID
    rule_id: str
    line: Msg
    decided_at: datetime | None  # the latest "needs_info" decision
    asked_at: datetime | None  # None until asked after that decision
    asked_by: str | None


def product_label(case: InvestigationCase) -> str | Msg:
    """ "PX-5001 Hydraulic hose assembly", or "our product" when the case has none."""
    if case.product is None:
        return Msg("req.no_product")
    return f"{case.product.sku} {case.product.name or ''}".strip()


def _first(value: Any) -> Any:
    return value[0] if isinstance(value, list) and len(value) == 1 else value


def request_line(flag: RiskFlag, product: str | Msg, file_name: str | None) -> Msg:
    """The email line for one flag, from its rule's fixed template.

    Falls back to "req.other" (product + rule id) when the flag lacks a value the
    template needs, e.g. a flag saved by an older rule version.
    """
    inputs = flag.inputs or {}
    file = file_name or Msg("req.the_document")
    rule = flag.rule_id

    def needs(*keys: str) -> bool:
        return all(inputs.get(k) not in (None, "", []) for k in keys)

    if rule in ("R001", "R003", "R010"):
        return Msg(f"req.{rule}", product=product)
    if rule == "R002" and needs("declared_origins"):
        return Msg("req.R002", product=product, values=inputs["declared_origins"])
    if rule == "R004" and needs("manufacturers"):
        return Msg("req.R004", product=product, values=inputs["manufacturers"])
    if rule == "R005" and needs("part_number"):
        return Msg("req.R005", product=product, part=inputs["part_number"])
    if rule == "R006":
        if needs("valid_from", "valid_to", "invoice_dates"):
            return Msg(
                "req.R006.covering",
                product=product,
                file=file,
                start=inputs["valid_from"],
                end=inputs["valid_to"],
                dates=inputs["invoice_dates"],
            )
        return Msg("req.R006", product=product, file=file)
    if rule == "R007":
        return Msg("req.R007", product=product, file=file)
    if rule == "R008" and needs("ship_from", "declared_origin"):
        return Msg(
            "req.R008",
            product=product,
            ship=inputs["ship_from"],
            origin=_first(inputs["declared_origin"]),
        )
    if rule == "R009":
        return Msg("req.R009", file=file)
    if rule == "R011" and needs("manufacturing_countries", "declared_origin"):
        return Msg(
            "req.R011",
            product=product,
            sites=inputs["manufacturing_countries"],
            origin=_first(inputs["declared_origin"]),
        )
    return Msg("req.other", product=product, rule=rule)


def latest_needs_info(session: Session, flag_ids: list[uuid.UUID]) -> dict[uuid.UUID, datetime]:
    """Time of each flag's latest "needs_info" decision (flags without one are left out)."""
    out: dict[uuid.UUID, datetime] = {}
    for fid, decisions in flags_service.decisions_for(session, flag_ids).items():
        times = [d.created_at for d in decisions if d.decision == "needs_info"]
        if times:
            out[fid] = max(times)
    return out


def asked_since_decision(flag: RiskFlag, decided_at: datetime | None) -> bool:
    """True if the supplier was asked after the latest "needs_info" decision."""
    if flag.info_requested_at is None:
        return False
    return decided_at is None or flag.info_requested_at >= decided_at


def open_requests(
    session: Session, workspace_id: uuid.UUID, supplier_id: uuid.UUID | None = None
) -> list[InfoRequest]:
    """Every open "needs more information" flag that the case's supplier can answer."""
    query = (
        select(RiskFlag, InvestigationCase)
        .join(InvestigationCase, InvestigationCase.id == RiskFlag.case_id)
        .where(
            RiskFlag.workspace_id == workspace_id,
            RiskFlag.status == "open",
            RiskFlag.review_status == "needs_info",
            InvestigationCase.archived_at.is_(None),
            InvestigationCase.supplier_id.is_not(None),
        )
        .options(selectinload(InvestigationCase.product))
        .order_by(InvestigationCase.title, RiskFlag.rule_id, RiskFlag.id)
    )
    if supplier_id is not None:
        query = query.where(InvestigationCase.supplier_id == supplier_id)
    rows = session.execute(query).all()
    if not rows:
        return []
    decided = latest_needs_info(session, [f.id for f, _ in rows])
    doc_ids = {f.document_id for f, _ in rows if f.document_id}
    files: dict[uuid.UUID, str] = {}
    if doc_ids:
        query = select(Document.id, Document.file_name).where(Document.id.in_(doc_ids))
        files = {doc_id: name for doc_id, name in session.execute(query).all()}
    out = []
    for flag, case in rows:
        asked = asked_since_decision(flag, decided.get(flag.id))
        out.append(
            InfoRequest(
                flag_id=flag.id,
                case_id=case.id,
                case_title=case.title,
                supplier_id=case.supplier_id,
                rule_id=flag.rule_id,
                line=request_line(flag, product_label(case), files.get(flag.document_id)),
                decided_at=decided.get(flag.id),
                asked_at=flag.info_requested_at if asked else None,
                asked_by=flag.info_requested_by if asked else None,
            )
        )
    return out


def mark_asked(session: Session, requests: list[InfoRequest], actor: str, now: datetime) -> int:
    """Record that the supplier was asked about these flags (audited). No commit."""
    if not requests:
        return 0
    by_id = {r.flag_id: r for r in requests}
    for flag in session.scalars(select(RiskFlag).where(RiskFlag.id.in_(by_id))):
        before = flag.info_requested_at
        flag.info_requested_at, flag.info_requested_by = now, actor
        session.add(
            AuditLog(
                workspace_id=flag.workspace_id,
                actor=actor,
                action="flag.info_requested",
                entity_type="risk_flag",
                entity_id=flag.id,
                before={"info_requested_at": before.isoformat() if before else None},
                after={"info_requested_at": now.isoformat(), "rule_id": flag.rule_id},
            )
        )
        session.add(
            CaseEvent(
                case_id=flag.case_id,
                type="flag.info_requested",
                payload={"flag_id": str(flag.id), "rule_id": flag.rule_id, "actor": actor},
            )
        )
    return len(by_id)
