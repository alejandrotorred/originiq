"""Run the rules for a case and keep its flags; record people's decisions on flags.

Steps for one case (called by cases.analyze, after claims are rebuilt):
1. load_facts: read claims, documents, fields and matches into plain CaseFacts.
2. run every enabled rule with its settings from rule_definition.
3. save the findings as risk_flag rows:
   - same fingerprint as an existing flag -> update it (keep the person's decision),
   - new fingerprint -> new flag,
   - an open flag no rule produced this time -> "resolved" (the problem went away).

The system never decides an origin here: flags point at problems and evidence.
"""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import (
    AuditLog,
    CaseEvent,
    Document,
    EntityMatchCandidate,
    FlagEvidence,
    InvestigationCase,
    OriginClaim,
    Product,
    ReviewDecision,
    RiskFlag,
    RuleDefinition,
    SourceRecord,
    Supplier,
)
from app.rules.base import CaseFacts, ClaimFact, DocFact, FieldFact, Finding, Place, Rule
from app.rules.definitions import RULES
from app.services.matching import effective_value

FLAG_DECISIONS = {"accept": "accepted", "dismiss": "dismissed", "needs_info": "needs_info"}


class FlagProblem(Exception):
    def __init__(self, code: str, message: str, status: int = 422):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


# ---------------------------------------------------------------- rule settings


def rule_settings(session: Session, workspace_id: uuid.UUID) -> dict[str, RuleDefinition]:
    """The workspace's rule rows, created from the code defaults on first use."""
    rows = {
        r.rule_id: r
        for r in session.scalars(
            select(RuleDefinition).where(RuleDefinition.workspace_id == workspace_id)
        )
    }
    for rule in RULES:
        if rule.rule_id not in rows:
            row = RuleDefinition(
                workspace_id=workspace_id,
                rule_id=rule.rule_id,
                enabled=True,
                params=dict(rule.default_params),
            )
            session.add(row)
            rows[rule.rule_id] = row
    session.flush()
    return rows


def effective_params(rule: Rule, row: RuleDefinition) -> dict[str, Any]:
    """Code defaults overlaid with the stored settings (a missing key falls back)."""
    return {**rule.default_params, **(row.params or {})}


# ---------------------------------------------------------------- facts


def place_of(source: SourceRecord) -> Place:
    loc = source.locator
    if source.kind == "document_page":
        return Place(
            label=f"{loc.get('file')} · page {loc.get('page')}",
            document_id=source.document_id,
            extraction_id=source.extraction_id,
            source_record_id=source.id,
            page=loc.get("page"),
            span_start=loc.get("start"),
            span_end=loc.get("end"),
            excerpt=(source.raw or {}).get("text"),
        )
    return Place(label=f"{loc.get('file')} · row {loc.get('row')}", source_record_id=source.id)


def load_facts(session: Session, case: InvestigationCase) -> CaseFacts:
    claims = session.scalars(
        select(OriginClaim)
        .where(OriginClaim.case_id == case.id)
        .options(selectinload(OriginClaim.source_record))
    ).all()
    documents = session.scalars(
        select(Document)
        .where(Document.case_id == case.id)
        .options(selectinload(Document.extractions))
        .order_by(Document.file_name)
    ).all()

    supplier_role, supplier_names = None, frozenset()
    if case.supplier_id:
        supplier = session.scalar(
            select(Supplier)
            .where(Supplier.id == case.supplier_id)
            .options(selectinload(Supplier.aliases))
        )
        assert supplier is not None
        supplier_role = supplier.role
        supplier_names = frozenset(
            [supplier.normalized_name, *(a.normalized_alias for a in supplier.aliases)]
        )

    product_sku, identifiers, product_place = None, frozenset(), None
    part_matches: dict[Any, str] = {}
    if case.product_id:
        product = session.scalar(
            select(Product)
            .where(Product.id == case.product_id)
            .options(selectinload(Product.identifiers), selectinload(Product.source_record))
        )
        assert product is not None
        product_sku = product.sku
        identifiers = frozenset(i.value for i in product.identifiers)
        product_place = place_of(product.source_record)
        # Best decision per part-number field for this product: confirmed > pending > rejected.
        rank = {"confirmed": 3, "pending": 2, "rejected": 1}
        for m in session.scalars(
            select(EntityMatchCandidate).where(
                EntityMatchCandidate.case_id == case.id,
                EntityMatchCandidate.product_id == product.id,
            )
        ):
            current = part_matches.get(m.extraction_id)
            if current is None or rank[m.status] > rank[current]:
                part_matches[m.extraction_id] = m.status

    def field_fact(document: Document, e) -> FieldFact:
        return FieldFact(
            extraction_id=e.id,
            field_name=e.field_name,
            raw_value=e.raw_value,
            value=effective_value(e),
            confidence=Decimal(e.confidence),
            review_status=e.review_status,
            details=e.details,
            place=Place(
                label=f"{document.file_name} · page {e.page_number}",
                document_id=document.id,
                extraction_id=e.id,
                page=e.page_number,
                span_start=e.span_start,
                span_end=e.span_end,
                excerpt=e.raw_value,
            ),
        )

    return CaseFacts(
        check_date=case.check_date or date.today(),
        supplier_role=supplier_role,
        supplier_names=supplier_names,
        product_sku=product_sku,
        product_identifiers=identifiers,
        product_place=product_place,
        claims=tuple(
            ClaimFact(
                claim_type=c.claim_type,
                value=c.value,
                source_kind=c.source_kind,
                asserted_by=c.asserted_by,
                value_as_printed=c.value_as_printed,
                asserted_on=c.asserted_on,
                place=place_of(c.source_record),
            )
            for c in claims
        ),
        documents=tuple(
            DocFact(
                id=d.id,
                file_name=d.file_name,
                doc_type=d.doc_type,
                fields=tuple(
                    field_fact(d, e)
                    for e in sorted(d.extractions, key=lambda e: (e.page_number, e.span_start))
                ),
            )
            for d in documents
        ),
        part_matches=part_matches,
    )


# ---------------------------------------------------------------- running


def run_rules(facts: CaseFacts, settings: dict[str, RuleDefinition]) -> list[tuple[Rule, Finding]]:
    """Every finding of every enabled rule, in rule order. Pure: no database writes."""
    out = []
    for rule in RULES:
        row = settings.get(rule.rule_id)
        if row is not None and not row.enabled:
            continue
        params = effective_params(rule, row) if row is not None else dict(rule.default_params)
        out.extend((rule, f) for f in rule.check(facts, params))
    return out


def _evidence_rows(finding: Finding) -> list[FlagEvidence]:
    return [
        FlagEvidence(
            position=i,
            source_record_id=ev.place.source_record_id,
            document_id=ev.place.document_id,
            extraction_id=ev.place.extraction_id,
            label=ev.place.label,
            page=ev.place.page,
            span_start=ev.place.span_start,
            span_end=ev.place.span_end,
            excerpt=ev.place.excerpt,
            note=str(ev.note),
            note_msg=ev.note.to_json(),
        )
        for i, ev in enumerate(finding.evidence)
    ]


def refresh_flags(session: Session, case: InvestigationCase) -> dict[str, int]:
    """Run the rules for a case and update its flags. Caller commits."""
    settings = rule_settings(session, case.workspace_id)
    findings = run_rules(load_facts(session, case), settings)
    existing = {
        f.fingerprint: f
        for f in session.scalars(
            select(RiskFlag)
            .where(RiskFlag.case_id == case.id)
            .options(selectinload(RiskFlag.evidence))
        )
    }
    now = datetime.now(UTC)
    seen: set[str] = set()
    created = 0
    for rule, finding in findings:
        fingerprint = f"{rule.rule_id}:{finding.key}"
        seen.add(fingerprint)
        flag = existing.get(fingerprint)
        if flag is None:
            flag = RiskFlag(
                workspace_id=case.workspace_id,
                case_id=case.id,
                rule_id=rule.rule_id,
                fingerprint=fingerprint,
                review_status="unreviewed",
                first_seen_at=now,
            )
            session.add(flag)
            created += 1
        flag.rule_version = rule.version
        flag.severity = finding.severity or rule.severity
        flag.dimension = rule.dimension
        flag.title = str(finding.title)  # English, as saved for the record
        flag.explanation = str(finding.explanation)
        flag.title_msg = finding.title.to_json()
        flag.explanation_msg = finding.explanation.to_json()
        flag.suggested_action = rule.suggested_action
        flag.inputs = _jsonable(finding.inputs)
        flag.supplier_id = case.supplier_id
        flag.product_id = case.product_id
        flag.document_id = finding.document_id
        flag.status = "open"
        flag.last_seen_at = now
        flag.evidence = _evidence_rows(finding)
    resolved = 0
    for fingerprint, flag in existing.items():
        if fingerprint not in seen and flag.status == "open":
            flag.status = "resolved"
            resolved += 1
    session.flush()
    return {"open": len(seen), "new": created, "resolved": resolved}


def _jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_jsonable(v) for v in value]
    if isinstance(value, Decimal | date | uuid.UUID):
        return str(value)
    return value


# ---------------------------------------------------------------- reading + decisions


def case_flags(session: Session, case: InvestigationCase) -> list[RiskFlag]:
    severity = {"high": 0, "medium": 1, "low": 2, "info": 3}
    flags = session.scalars(
        select(RiskFlag).where(RiskFlag.case_id == case.id).options(selectinload(RiskFlag.evidence))
    ).all()
    return sorted(
        flags, key=lambda f: (f.status != "open", severity[f.severity], f.rule_id, f.title)
    )


def get_flag(session: Session, workspace_id: uuid.UUID, flag_id: uuid.UUID) -> RiskFlag | None:
    return session.scalar(
        select(RiskFlag)
        .where(RiskFlag.id == flag_id, RiskFlag.workspace_id == workspace_id)
        .options(selectinload(RiskFlag.evidence))
    )


def decisions_for(session: Session, flag_ids: list[uuid.UUID]) -> dict[uuid.UUID, list]:
    out: dict[uuid.UUID, list] = {i: [] for i in flag_ids}
    if not flag_ids:
        return out
    for d in session.scalars(
        select(ReviewDecision)
        .where(ReviewDecision.target_type == "flag", ReviewDecision.target_id.in_(flag_ids))
        .order_by(ReviewDecision.created_at, ReviewDecision.id)
    ):
        out[d.target_id].append(d)
    return out


def decide(
    session: Session, flag: RiskFlag, decision: str, actor: str, note: str | None
) -> RiskFlag:
    """Record a person's decision on a flag (append-only), audit it, update the flag."""
    if decision not in FLAG_DECISIONS:
        raise FlagProblem("bad_decision", "Use accept, dismiss or needs_info.")
    note = (note or "").strip() or None
    if decision == "dismiss" and not note:
        raise FlagProblem("note_required", "Say why the flag is dismissed (a note is required).")
    before = flag.review_status
    flag.review_status = FLAG_DECISIONS[decision]
    session.add(
        ReviewDecision(
            workspace_id=flag.workspace_id,
            case_id=flag.case_id,
            target_type="flag",
            target_id=flag.id,
            decision=decision,
            note=note,
            decided_by=actor,
            # Set here, not by the database: now() is fixed for a whole transaction,
            # and the history must keep its order even then.
            created_at=datetime.now(UTC),
        )
    )
    session.add(
        AuditLog(
            workspace_id=flag.workspace_id,
            actor=actor,
            action=f"flag.{decision}",
            entity_type="risk_flag",
            entity_id=flag.id,
            before={"review_status": before},
            after={"review_status": flag.review_status, "note": note},
        )
    )
    session.add(
        CaseEvent(
            case_id=flag.case_id,
            type=f"flag.{decision}",
            payload={"flag_id": str(flag.id), "rule_id": flag.rule_id, "actor": actor},
        )
    )
    session.commit()
    return flag
