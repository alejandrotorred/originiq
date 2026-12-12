"""Routes for cases, their documents, match decisions and claims.

Routes stay thin: check input, call app/services/cases.py (and matching/claims),
shape the response. Every path includes the workspace id (D-014).
"""

import uuid
from collections import Counter
from datetime import date

from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import ActorDep, LocaleDep, SessionDep, WorkspaceDep
from app.api.documents import summary_fields
from app.db.models import (
    EntityMatchCandidate,
    InvestigationCase,
    OriginClaim,
    RiskFlag,
    SourceRecord,
)
from app.i18n import DEFAULT_LOCALE, localize_label, localized, rule_text, t
from app.i18n.messages import MESSAGES
from app.rules.definitions import RULES, RULES_BY_ID, invoice_dates
from app.schemas.cases import (
    AnalyzeOut,
    AttachIn,
    CaseDetail,
    CaseIn,
    CaseSummary,
    ClaimOut,
    ConclusionEvidenceOut,
    ConclusionFlagOut,
    ConclusionIn,
    ConclusionOut,
    DeleteCaseIn,
    DimensionOut,
    EvidenceOut,
    FlagDecisionIn,
    FlagDecisionOut,
    FlagEvidenceOut,
    FlagOut,
    MatchDecisionIn,
    MatchEntity,
    MatchOut,
    MentionOut,
    PeriodIn,
    RuleOut,
    SetAsideOut,
    SourceRef,
    UnconfirmedReadingOut,
)
from app.schemas.catalog import ProductSummary, SupplierSummary
from app.schemas.documents import DocumentSummary
from app.services import (
    cases,
    claims,
    conclusion,
    dashboard,
    flags,
    info_requests,
    matching,
    overview,
)

router = APIRouter(tags=["cases"])


# ---------------------------------------------------------------- shaping


def source_ref(source: SourceRecord, locale: str = DEFAULT_LOCALE) -> SourceRef:
    loc = source.locator
    if source.kind == "document_page":
        return SourceRef(
            kind=source.kind,
            label=localize_label(f"{loc.get('file')} · page {loc.get('page')}", locale),
            document_id=source.document_id,
            page=loc.get("page"),
            span_start=loc.get("start"),
            span_end=loc.get("end"),
            excerpt=source.raw.get("text"),
        )
    return SourceRef(
        kind=source.kind,
        label=localize_label(f"{loc.get('file')} · row {loc.get('row')}", locale),
        document_id=None,
        page=None,
        span_start=None,
        span_end=None,
        excerpt=None,
    )


def match_out(c: EntityMatchCandidate) -> MatchOut:
    e = c.extraction
    if c.entity_type == "supplier":
        entity = MatchEntity(
            id=c.supplier.id, code=c.supplier.supplier_code, label=c.supplier.legal_name
        )
    else:
        entity = MatchEntity(id=c.product.id, code=c.product.sku, label=c.product.name)
    return MatchOut(
        id=c.id,
        extraction_id=e.id,
        document_id=e.document_id,
        document_name=e.document.file_name,
        page_number=e.page_number,
        mention_field=e.field_name,
        mention_text=e.raw_value,
        entity_type=c.entity_type,
        entity=entity,
        method=c.method,
        score=c.score,
        features=c.features,
        status=c.status,
        decided_by=c.decided_by,
        decided_at=c.decided_at,
        note=c.note,
    )


def mention_out(e) -> MentionOut:
    return MentionOut(
        extraction_id=e.id,
        document_id=e.document_id,
        document_name=e.document.file_name,
        field_name=e.field_name,
        raw_value=e.raw_value,
    )


def claim_out(c: OriginClaim, locale: str = DEFAULT_LOCALE) -> ClaimOut:
    return ClaimOut(
        id=c.id,
        claim_type=c.claim_type,
        value=c.value,
        value_as_printed=c.value_as_printed,
        asserted_by=c.asserted_by,
        asserted_by_supplier_id=c.asserted_by_supplier_id,
        asserted_on=c.asserted_on,
        source_kind=c.source_kind,
        status=c.status,
        origin_kind=c.origin_kind,
        preference_agreement=c.preference_agreement,
        source=source_ref(c.source_record, locale),
        evidence=[
            EvidenceOut(
                relation=ev.relation,
                related_claim_id=ev.related_claim_id,
                excerpt=ev.excerpt,
                source=source_ref(ev.source_record, locale),
            )
            for ev in c.evidence
        ],
    )


def field_label(field: str, locale: str) -> str:
    """A field name in words; a field with no label yet is shown by its name."""
    key = f"field.{field}"
    return t(locale, key) if key in MESSAGES[DEFAULT_LOCALE] else field.replace("_", " ")


def flag_out(flag: RiskFlag, decisions: list, locale: str = DEFAULT_LOCALE) -> FlagOut:
    """A flag for the API, its texts in the requested language (D-041)."""
    rule = RULES_BY_ID[flag.rule_id]
    name, description, action = rule_text(rule, locale)
    return FlagOut(
        id=flag.id,
        rule_id=flag.rule_id,
        rule_version=flag.rule_version,
        rule_name=name,
        rule_description=description,
        severity=flag.severity,
        dimension=flag.dimension,
        title=localized(flag.title, flag.title_msg, locale),
        explanation=localized(flag.explanation, flag.explanation_msg, locale),
        # English keeps the action saved with the flag; other languages use the rule's.
        suggested_action=flag.suggested_action if locale == DEFAULT_LOCALE else action,
        inputs=flag.inputs,
        document_id=flag.document_id,
        status=flag.status,
        resolved_reason=flag.resolved_reason,
        unconfirmed_readings=[
            UnconfirmedReadingOut(
                **{k: v for k, v in r.items() if k != "label"},
                field_label=field_label(r["field"], locale),
                label=localize_label(r["label"], locale) or r["label"],
            )
            for r in flag.unconfirmed_readings or []
        ],
        review_status=flag.review_status,
        first_seen_at=flag.first_seen_at,
        last_seen_at=flag.last_seen_at,
        evidence=[
            FlagEvidenceOut(
                label=localize_label(ev.label, locale),
                note=localized(ev.note, ev.note_msg, locale),
                document_id=ev.document_id,
                extraction_id=ev.extraction_id,
                page=ev.page,
                span_start=ev.span_start,
                span_end=ev.span_end,
                excerpt=ev.excerpt,
            )
            for ev in flag.evidence
        ],
        decisions=[
            FlagDecisionOut(
                decision=d.decision,
                note=d.note,
                decided_by=d.decided_by,
                decided_at=d.created_at,
                inputs_then=d.inputs_then,
            )
            for d in decisions
        ],
        **asked_fields(flag, decisions),
    )


def asked_fields(flag: RiskFlag, decisions: list) -> dict:
    """When the supplier was asked about this flag, if after its latest needs_info (D-057)."""
    decided = max((d.created_at for d in decisions if d.decision == "needs_info"), default=None)
    if flag.review_status != "needs_info" or not info_requests.asked_since_decision(flag, decided):
        return {"info_requested_at": None, "info_requested_by": None}
    return {
        "info_requested_at": flag.info_requested_at,
        "info_requested_by": flag.info_requested_by,
    }


def detail_out(
    session: Session, case: InvestigationCase, locale: str = DEFAULT_LOCALE
) -> CaseDetail:
    candidates = session.scalars(
        select(EntityMatchCandidate)
        .where(EntityMatchCandidate.case_id == case.id)
        .options(
            selectinload(EntityMatchCandidate.extraction),
            selectinload(EntityMatchCandidate.supplier),
            selectinload(EntityMatchCandidate.product),
        )
    ).all()
    mentions = matching.case_mentions(session, case)
    # A mention is "unmatched" when no candidate is confirmed or still open for it.
    resolved = {c.extraction_id for c in candidates if c.status != "rejected"}
    # Other products' part numbers in a multi-product document are not "unmatched" (D-052).
    for scope in claims.case_scopes(session, case).values():
        resolved |= scope.set_aside
    set_aside = claims.set_aside_lines(session, case)
    claim_rows = session.scalars(
        select(OriginClaim)
        .where(OriginClaim.case_id == case.id)
        .options(
            selectinload(OriginClaim.source_record),
            selectinload(OriginClaim.evidence),
        )
        .order_by(OriginClaim.claim_type, OriginClaim.source_kind.desc(), OriginClaim.asserted_by)
    ).all()
    flag_rows = flags.case_flags(session, case)
    decisions = flags.history_for(session, [f.id for f in flag_rows])
    facts = flags.load_facts(session, case)
    order = {e.id: i for i, e in enumerate(mentions)}
    candidates = sorted(candidates, key=lambda c: (order.get(c.extraction_id, 0), -c.score))
    case_docs = cases.case_documents(session, case)
    doc_summaries = [DocumentSummary(**summary_fields(d)) for d in case_docs]
    analyzed_at = cases.last_analyzed(session, case)
    waiting = overview.waiting_for_info(session, flag_rows)
    step = overview.next_step(
        documents=len(doc_summaries),
        pending_fields=sum(d.pending_count for d in doc_summaries),
        pending_matches=sum(c.status == "pending" for c in candidates),
        analysed=analyzed_at is not None,
        unreviewed_flags=sum(
            f.status == "open" and f.review_status == "unreviewed" for f in flag_rows
        ),
        waiting_flags=waiting.flags,
    )
    invoices = [day for day, _, _ in invoice_dates(facts)]
    return CaseDetail(
        id=case.id,
        title=case.title,
        status=case.status,
        check_date=case.check_date,
        jurisdiction=case.jurisdiction,
        period_start=case.period_start,
        period_end=case.period_end,
        suggested_period_start=min(invoices, default=None),
        suggested_period_end=max(invoices, default=None),
        archived_at=case.archived_at,
        archived_by=case.archived_by,
        can_delete=cases.decision_count(session, case) == 0,
        supplier=SupplierSummary.model_validate(case.supplier) if case.supplier else None,
        product=ProductSummary.model_validate(case.product) if case.product else None,
        documents=doc_summaries,
        matches=[match_out(c) for c in candidates],
        unmatched=[mention_out(e) for e in mentions if e.id not in resolved],
        needs_review=[mention_out(e) for e in claims.needs_review(session, case)],
        set_aside=[
            SetAsideOut(
                **mention_out(s.extraction).model_dump(),
                value=matching.effective_value(s.extraction),
                part_number=s.part_number,
            )
            for s in set_aside
        ],
        claims=[claim_out(c, locale) for c in claim_rows],
        flags=[flag_out(f, decisions[f.id], locale) for f in flag_rows],
        dimensions=[
            DimensionOut(**d) for d in dashboard.dimensions(session, case, facts, flag_rows)
        ],
        analyzed_at=analyzed_at,
        conclusions=conclusions_out(session, case, locale),
        next_step=step,
        waiting_flags=waiting.flags,
        waiting_rules=waiting.rules,
        waiting_since=waiting.since,
        waiting_asked_at=waiting.asked_at,
    )


def conclusions_out(
    session: Session, case: InvestigationCase, locale: str = DEFAULT_LOCALE
) -> list[ConclusionOut]:
    rows = conclusion.case_conclusions(session, case)
    if not rows:
        return []
    present = conclusion.current_statements(session, case)
    today = case.check_date or date.today()
    out = []
    for d in rows:
        p = d.payload or {}
        valid_until = date.fromisoformat(p["valid_until"]) if p.get("valid_until") else None
        out.append(
            ConclusionOut(
                id=d.id,
                country=p.get("country", ""),
                origin_kind=p.get("origin_kind", ""),
                framework=p.get("framework"),
                jurisdiction=p.get("jurisdiction"),
                valid_until=valid_until,
                expired=valid_until is not None and valid_until < today,
                note=d.note,
                decided_by=d.decided_by,
                decided_at=d.created_at,
                evidence=[
                    ConclusionEvidenceOut(
                        claim_type=e["claim_type"],
                        value=e["value"],
                        value_as_printed=e.get("value_as_printed"),
                        asserted_by=e.get("asserted_by", ""),
                        origin_kind=e.get("origin_kind"),
                        preference_agreement=e.get("preference_agreement"),
                        label=localize_label(e.get("label", ""), locale),
                        excerpt=e.get("excerpt"),
                        document_id=e.get("document_id"),
                        still_in_case=(e["claim_type"], e["value"], e.get("source_record_id"))
                        in present,
                    )
                    for e in p.get("evidence", [])
                ],
                open_high_flags=[ConclusionFlagOut(**f) for f in p.get("open_high_flags", [])],
            )
        )
    return out


def get_case_or_404(session: Session, workspace: WorkspaceDep, case_id: uuid.UUID):
    case = cases.get_case(session, workspace.id, case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


# ---------------------------------------------------------------- routes


@router.get("/workspaces/{workspace_id}/cases", response_model=list[CaseSummary])
def list_cases(workspace: WorkspaceDep, session: SessionDep, archived: bool = False):
    """Active cases; `?archived=true` adds the archived ones (D-055)."""
    out = []
    for case in cases.list_cases(session, workspace.id, include_archived=archived):
        candidates = session.scalars(
            select(EntityMatchCandidate.status).where(EntityMatchCandidate.case_id == case.id)
        ).all()
        claim_count = len(
            session.scalars(select(OriginClaim.id).where(OriginClaim.case_id == case.id)).all()
        )
        open_severities = session.scalars(
            select(RiskFlag.severity).where(RiskFlag.case_id == case.id, RiskFlag.status == "open")
        ).all()
        out.append(
            CaseSummary(
                id=case.id,
                title=case.title,
                status=case.status,
                check_date=case.check_date,
                period_start=case.period_start,
                period_end=case.period_end,
                archived_at=case.archived_at,
                supplier=SupplierSummary.model_validate(case.supplier) if case.supplier else None,
                product=ProductSummary.model_validate(case.product) if case.product else None,
                document_count=len(cases.case_documents(session, case)),
                pending_matches=sum(s == "pending" for s in candidates),
                claim_count=claim_count,
                open_flags=len(open_severities),
                flags_by_severity=dict(Counter(open_severities)),
            )
        )
    return out


@router.post("/workspaces/{workspace_id}/cases", response_model=CaseDetail, status_code=201)
def create_case(workspace: WorkspaceDep, body: CaseIn, session: SessionDep, actor: ActorDep):
    case = cases.create_case(
        session,
        workspace.id,
        body.title,
        actor,
        supplier_id=body.supplier_id,
        product_id=body.product_id,
        check_date=body.check_date,
        jurisdiction=body.jurisdiction,
        period_start=body.period_start,
        period_end=body.period_end,
    )
    return detail_out(session, case)


@router.post("/workspaces/{workspace_id}/cases/{case_id}/period", response_model=CaseDetail)
def set_period(
    workspace: WorkspaceDep,
    case_id: uuid.UUID,
    body: PeriodIn,
    session: SessionDep,
    actor: ActorDep,
    locale: LocaleDep,
):
    """Set, change or clear the period the case covers (D-054)."""
    case = get_case_or_404(session, workspace, case_id)
    cases.set_period(session, case, body.period_start, body.period_end, actor)
    return detail_out(session, case, locale)


@router.post("/workspaces/{workspace_id}/cases/{case_id}/archive", response_model=CaseDetail)
def archive_case(
    workspace: WorkspaceDep,
    case_id: uuid.UUID,
    session: SessionDep,
    actor: ActorDep,
    locale: LocaleDep,
):
    case = get_case_or_404(session, workspace, case_id)
    cases.archive_case(session, case, actor)
    return detail_out(session, case, locale)


@router.post("/workspaces/{workspace_id}/cases/{case_id}/restore", response_model=CaseDetail)
def restore_case(
    workspace: WorkspaceDep,
    case_id: uuid.UUID,
    session: SessionDep,
    actor: ActorDep,
    locale: LocaleDep,
):
    case = get_case_or_404(session, workspace, case_id)
    cases.restore_case(session, case, actor)
    return detail_out(session, case, locale)


@router.post("/workspaces/{workspace_id}/cases/{case_id}/delete", status_code=204)
def delete_case(
    workspace: WorkspaceDep,
    case_id: uuid.UUID,
    body: DeleteCaseIn,
    session: SessionDep,
    actor: ActorDep,
):
    """Delete a case with no review decisions; the title must be typed to confirm (D-055).

    A POST with a body, not DELETE: the confirmation travels with the request.
    """
    case = get_case_or_404(session, workspace, case_id)
    if body.confirm_title.strip() != case.title:
        raise cases.CaseProblem("case_title_mismatch", "Type the case title exactly to delete it.")
    cases.delete_case(session, case, actor)
    return Response(status_code=204)


@router.get("/workspaces/{workspace_id}/cases/{case_id}", response_model=CaseDetail)
def case_detail(
    workspace: WorkspaceDep, case_id: uuid.UUID, session: SessionDep, locale: LocaleDep
):
    return detail_out(session, get_case_or_404(session, workspace, case_id), locale)


@router.post("/workspaces/{workspace_id}/cases/{case_id}/conclusion", response_model=CaseDetail)
def record_conclusion(
    workspace: WorkspaceDep,
    case_id: uuid.UUID,
    body: ConclusionIn,
    session: SessionDep,
    actor: ActorDep,
    locale: LocaleDep,
):
    """The analyst records the origin. The system checks the record is complete, not right."""
    case = get_case_or_404(session, workspace, case_id)
    conclusion.record_conclusion(
        session, case, conclusion.ConclusionInput(**body.model_dump()), actor
    )
    return detail_out(session, case, locale)


@router.post("/workspaces/{workspace_id}/cases/{case_id}/documents", response_model=CaseDetail)
def attach_document(
    workspace: WorkspaceDep,
    case_id: uuid.UUID,
    body: AttachIn,
    session: SessionDep,
    actor: ActorDep,
    locale: LocaleDep,
):
    case = get_case_or_404(session, workspace, case_id)
    cases.attach_document(session, case, body.document_id, actor)
    return detail_out(session, case, locale)


@router.delete(
    "/workspaces/{workspace_id}/cases/{case_id}/documents/{document_id}",
    response_model=CaseDetail,
)
def detach_document(
    workspace: WorkspaceDep,
    case_id: uuid.UUID,
    document_id: uuid.UUID,
    session: SessionDep,
    actor: ActorDep,
    locale: LocaleDep,
):
    case = get_case_or_404(session, workspace, case_id)
    cases.detach_document(session, case, document_id, actor)
    return detail_out(session, case, locale)


@router.post("/workspaces/{workspace_id}/cases/{case_id}/analyze", response_model=AnalyzeOut)
def analyze_case(
    workspace: WorkspaceDep,
    case_id: uuid.UUID,
    session: SessionDep,
    actor: ActorDep,
    locale: LocaleDep,
):
    case = get_case_or_404(session, workspace, case_id)
    summary = cases.analyze(session, case, actor)
    return AnalyzeOut(
        new_candidates=summary["new_candidates"],
        claims=summary["claims"],
        evidence=summary["evidence"],
        contradictions=summary["contradictions"],
        open_flags=summary["flags"]["open"],
        new_flags=summary["flags"]["new"],
        resolved_flags=summary["flags"]["resolved"],
        case=detail_out(session, case, locale),
    )


@router.post(
    "/workspaces/{workspace_id}/match-candidates/{candidate_id}/decision", response_model=MatchOut
)
def decide_match(
    workspace: WorkspaceDep,
    candidate_id: uuid.UUID,
    body: MatchDecisionIn,
    session: SessionDep,
    actor: ActorDep,
):
    candidate = matching.get_candidate(session, workspace.id, candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Match candidate not found")
    return match_out(matching.decide(session, candidate, body.decision, actor, body.note))


@router.get("/workspaces/{workspace_id}/flags/{flag_id}", response_model=FlagOut)
def flag_detail(
    workspace: WorkspaceDep, flag_id: uuid.UUID, session: SessionDep, locale: LocaleDep
):
    flag = flags.get_flag(session, workspace.id, flag_id)
    if flag is None:
        raise HTTPException(status_code=404, detail="Flag not found")
    return flag_out(flag, flags.history_for(session, [flag.id])[flag.id], locale)


@router.post("/workspaces/{workspace_id}/flags/{flag_id}/decision", response_model=FlagOut)
def decide_flag(
    workspace: WorkspaceDep,
    flag_id: uuid.UUID,
    body: FlagDecisionIn,
    session: SessionDep,
    actor: ActorDep,
    locale: LocaleDep,
):
    flag = flags.get_flag(session, workspace.id, flag_id)
    if flag is None:
        raise HTTPException(status_code=404, detail="Flag not found")
    flags.decide(session, flag, body.decision, actor, body.note)
    return flag_out(flag, flags.history_for(session, [flag.id])[flag.id], locale)


@router.get("/workspaces/{workspace_id}/rules", response_model=list[RuleOut])
def list_rules(workspace: WorkspaceDep, session: SessionDep, locale: LocaleDep):
    """The rules with this workspace's settings (thresholds live in rule_definition)."""
    settings = flags.rule_settings(session, workspace.id)
    session.commit()
    out = []
    for r in RULES:
        name, description, action = rule_text(r, locale)
        out.append(
            RuleOut(
                rule_id=r.rule_id,
                version=r.version,
                name=name,
                severity=r.severity,
                dimension=r.dimension,
                description=description,
                suggested_action=action,
                enabled=settings[r.rule_id].enabled,
                params=flags.effective_params(r, settings[r.rule_id]),
            )
        )
    return out
