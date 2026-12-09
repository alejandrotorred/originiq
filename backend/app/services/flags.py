"""Run the rules for a case and keep its flags; record people's decisions on flags.

Steps for one case (called by cases.analyze, after claims are rebuilt):
1. load_facts: read claims, documents, fields and matches into plain CaseFacts.
2. run every enabled rule with its settings from rule_definition.
3. save the findings as risk_flag rows:
   - same fingerprint as an existing flag -> update it and keep the person's decision,
     unless the values differ from what the person saw when deciding: then the flag goes
     back to "unreviewed" and its history says why (D-046),
   - new fingerprint -> new flag,
   - an open flag no rule produced this time -> "resolved", with the reason
     (data changed, document removed, rule disabled, rule changed).
4. mark each flag that rests on a low-confidence reading nobody has checked yet
   (D-050), so the person confirms that reading before trusting the flag.

The system never decides an origin here: flags point at problems and evidence.
"""

import uuid
from dataclasses import dataclass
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
from app.rules.definitions import RULES, RULES_BY_ID
from app.services.claims import case_scopes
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

    # Fields about another part number in a multi-product document are not shown to
    # the rules at all (D-052): R005 and R009 must not flag every other product listed.
    scopes = case_scopes(session, case, list(documents))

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
                origin_kind=c.origin_kind,
                agreement=c.preference_agreement,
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
                    if e.id not in scopes[d.id].set_aside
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


# ---------------------------------------------------------------- unconfirmed readings (D-050)

# R009 is the flag that asks for those readings to be checked, so it is not marked; its
# confidence threshold is the one used here, so both always agree.
LOW_CONFIDENCE_RULE = "R009"


def low_confidence_threshold(settings: dict[str, RuleDefinition]) -> Decimal:
    rule = RULES_BY_ID[LOW_CONFIDENCE_RULE]
    row = settings.get(LOW_CONFIDENCE_RULE)
    params = effective_params(rule, row) if row is not None else dict(rule.default_params)
    return Decimal(str(params["min_confidence"]))


def unconfirmed_readings(
    rule: Rule, finding: Finding, facts: CaseFacts, threshold: Decimal
) -> list[dict[str, Any]]:
    """Readings in a finding's evidence that nobody has checked and that are unsure.

    A reading counts when it is still "pending" review and its confidence is below the
    threshold. Confirmed, corrected and rejected readings never count. The flag itself
    is kept (an expired declaration may really be expired); it only says it depends on
    these readings. Pure: no database.
    """
    if rule.rule_id == LOW_CONFIDENCE_RULE:
        return []
    fields = {f.extraction_id: (d, f) for d in facts.documents for f in d.fields}
    out: list[dict[str, Any]] = []
    seen: set[Any] = set()
    for ev in finding.evidence:
        hit = fields.get(ev.place.extraction_id) if ev.place.extraction_id else None
        if hit is None or ev.place.extraction_id in seen:
            continue
        doc, f = hit
        if f.review_status != "pending" or f.confidence >= threshold:
            continue
        seen.add(ev.place.extraction_id)
        out.append(
            {
                "extraction_id": str(f.extraction_id),
                "document_id": str(doc.id),
                "field": f.field_name,
                "raw_value": f.raw_value,
                "read_as": f.value,
                "confidence": str(f.confidence),
                "label": f.place.label,
            }
        )
    return out


# ---------------------------------------------------------------- decision snapshots (D-046)


def snapshot(flag: RiskFlag) -> dict[str, Any]:
    """What a person sees when deciding on a flag: rule version, values and evidence.

    Saved in the decision's payload, so we can always show on which evidence it was made.
    """
    return {
        "rule_version": flag.rule_version,
        "inputs": flag.inputs,
        "evidence": [
            {"label": ev.label, "excerpt": ev.excerpt, "note": ev.note} for ev in flag.evidence
        ],
    }


def _comparable(rule_id: str, rule_version: str, inputs: dict[str, Any]) -> dict[str, Any]:
    """The part of a snapshot that must stay the same for a decision to still hold.

    Inputs that move with time alone (a rule's volatile_inputs, e.g. R006's check_date)
    are left out; otherwise every decision on R006 would reopen the next day.
    """
    rule = RULES_BY_ID.get(rule_id)
    volatile = rule.volatile_inputs if rule else frozenset()
    return {
        "rule_version": rule_version,
        "inputs": {k: v for k, v in inputs.items() if k not in volatile},
    }


def decision_still_holds(flag: RiskFlag, last: ReviewDecision | None) -> bool:
    """True if the flag still shows what the person decided on.

    Decisions saved before D-046 have no snapshot; we cannot compare them, so they hold.
    """
    if last is None or not last.payload or "inputs" not in last.payload:
        return True
    then = _comparable(flag.rule_id, last.payload.get("rule_version", ""), last.payload["inputs"])
    return then == _comparable(flag.rule_id, flag.rule_version, flag.inputs)


def _latest_decisions(session: Session, flag_ids: list[uuid.UUID]) -> dict[uuid.UUID, Any]:
    return {fid: ds[-1] for fid, ds in decisions_for(session, flag_ids).items() if ds}


def _reopen(session: Session, flag: RiskFlag, last: ReviewDecision) -> None:
    """Send a decided flag back to "unreviewed": its values are not the ones decided on."""
    before = flag.review_status
    flag.review_status = "unreviewed"
    then = (last.payload or {}).get("inputs", {})
    session.add(
        AuditLog(
            workspace_id=flag.workspace_id,
            actor="system",
            action="flag.reopened",
            entity_type="risk_flag",
            entity_id=flag.id,
            before={"review_status": before, "inputs": then},
            after={"review_status": "unreviewed", "inputs": flag.inputs},
        )
    )
    session.add(
        CaseEvent(
            case_id=flag.case_id,
            type="flag.reopened",
            payload={
                "flag_id": str(flag.id),
                "rule_id": flag.rule_id,
                "previous_review_status": before,
                "inputs_then": then,
                "actor": "system",
            },
            created_at=datetime.now(UTC),
        )
    )


def resolved_reason(
    flag: RiskFlag, settings: dict[str, RuleDefinition], case_document_ids: set[uuid.UUID]
) -> str:
    """Why a flag no rule produced this time went away. Checked in this order:

    1. rule_disabled: someone switched the rule off (the problem may still be there),
    2. rule_changed: the rule's logic changed (new version in the code),
    3. document_removed: a document in its evidence is no longer in the case,
    4. data_changed: otherwise the values changed (a field corrected, a record updated).
    """
    row = settings.get(flag.rule_id)
    rule = RULES_BY_ID.get(flag.rule_id)
    if rule is None or (row is not None and not row.enabled):
        return "rule_disabled"
    if flag.rule_version != rule.version:
        return "rule_changed"
    evidence_docs = {ev.document_id for ev in flag.evidence if ev.document_id}
    if flag.document_id:
        evidence_docs.add(flag.document_id)
    if evidence_docs - case_document_ids:
        return "document_removed"
    return "data_changed"


def refresh_flags(session: Session, case: InvestigationCase) -> dict[str, int]:
    """Run the rules for a case and update its flags. Caller commits."""
    settings = rule_settings(session, case.workspace_id)
    facts = load_facts(session, case)
    findings = run_rules(facts, settings)
    threshold = low_confidence_threshold(settings)
    existing = {
        f.fingerprint: f
        for f in session.scalars(
            select(RiskFlag)
            .where(RiskFlag.case_id == case.id)
            .options(selectinload(RiskFlag.evidence))
        )
    }
    latest = _latest_decisions(session, [f.id for f in existing.values()])
    now = datetime.now(UTC)
    seen: set[str] = set()
    created = reopened = 0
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
        flag.resolved_reason = None
        flag.last_seen_at = now
        flag.evidence = _evidence_rows(finding)
        flag.unconfirmed_readings = unconfirmed_readings(rule, finding, facts, threshold)
        last = latest.get(flag.id)
        if flag.review_status != "unreviewed" and not decision_still_holds(flag, last):
            _reopen(session, flag, last)
            reopened += 1
    case_document_ids = {d.id for d in facts.documents}
    resolved = 0
    for fingerprint, flag in existing.items():
        if fingerprint not in seen and flag.status == "open":
            flag.status = "resolved"
            flag.resolved_reason = resolved_reason(flag, settings, case_document_ids)
            resolved += 1
    session.flush()
    return {"open": len(seen), "new": created, "resolved": resolved, "reopened": reopened}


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


def reopen_events(session: Session, flag_ids: list[uuid.UUID]) -> dict[uuid.UUID, list]:
    """The "reopened by the system" events of each flag, oldest first (for the history)."""
    out: dict[uuid.UUID, list] = {i: [] for i in flag_ids}
    if not flag_ids:
        return out
    wanted = {str(i): i for i in flag_ids}
    for e in session.scalars(
        select(CaseEvent)
        .where(
            CaseEvent.type == "flag.reopened",
            CaseEvent.payload["flag_id"].astext.in_(list(wanted)),
        )
        .order_by(CaseEvent.created_at, CaseEvent.id)
    ):
        out[wanted[e.payload["flag_id"]]].append(e)
    return out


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
            payload=snapshot(flag),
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


@dataclass(frozen=True)
class HistoryEntry:
    """One line of a flag's history: a person's decision, or a reopening by the system."""

    decision: str  # accept | dismiss | needs_info | reopened
    note: str | None
    decided_by: str
    created_at: datetime
    inputs_then: dict[str, Any] | None = None  # reopened: the values the decision was made on


def history_for(session: Session, flag_ids: list[uuid.UUID]) -> dict[uuid.UUID, list]:
    """Decisions and system reopenings of each flag, merged in time order."""
    decisions = decisions_for(session, flag_ids)
    reopened = reopen_events(session, flag_ids)
    out: dict[uuid.UUID, list] = {}
    for fid in flag_ids:
        entries = [
            HistoryEntry(d.decision, d.note, d.decided_by, d.created_at) for d in decisions[fid]
        ] + [
            HistoryEntry(
                "reopened", None, "system", e.created_at, (e.payload or {}).get("inputs_then")
            )
            for e in reopened[fid]
        ]
        out[fid] = sorted(entries, key=lambda h: h.created_at)
    return out
