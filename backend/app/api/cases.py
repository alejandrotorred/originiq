"""Routes for cases, their documents, match decisions and claims.

Routes stay thin: check input, call app/services/cases.py (and matching/claims),
shape the response. Every path includes the workspace id (D-014).
"""

import uuid

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import ActorDep, SessionDep, WorkspaceDep
from app.api.documents import summary_fields
from app.db.models import (
    EntityMatchCandidate,
    InvestigationCase,
    OriginClaim,
    SourceRecord,
)
from app.schemas.cases import (
    AnalyzeOut,
    AttachIn,
    CaseDetail,
    CaseIn,
    CaseSummary,
    ClaimOut,
    EvidenceOut,
    MatchDecisionIn,
    MatchEntity,
    MatchOut,
    MentionOut,
    SourceRef,
)
from app.schemas.catalog import ProductSummary, SupplierSummary
from app.schemas.documents import DocumentSummary
from app.services import cases, claims, matching

router = APIRouter(tags=["cases"])


# ---------------------------------------------------------------- shaping


def source_ref(source: SourceRecord) -> SourceRef:
    loc = source.locator
    if source.kind == "document_page":
        return SourceRef(
            kind=source.kind,
            label=f"{loc.get('file')} · page {loc.get('page')}",
            document_id=source.document_id,
            page=loc.get("page"),
            span_start=loc.get("start"),
            span_end=loc.get("end"),
            excerpt=source.raw.get("text"),
        )
    return SourceRef(
        kind=source.kind,
        label=f"{loc.get('file')} · row {loc.get('row')}",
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


def claim_out(c: OriginClaim) -> ClaimOut:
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
        source=source_ref(c.source_record),
        evidence=[
            EvidenceOut(
                relation=ev.relation,
                related_claim_id=ev.related_claim_id,
                excerpt=ev.excerpt,
                source=source_ref(ev.source_record),
            )
            for ev in c.evidence
        ],
    )


def detail_out(session: Session, case: InvestigationCase) -> CaseDetail:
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
    claim_rows = session.scalars(
        select(OriginClaim)
        .where(OriginClaim.case_id == case.id)
        .options(
            selectinload(OriginClaim.source_record),
            selectinload(OriginClaim.evidence),
        )
        .order_by(OriginClaim.claim_type, OriginClaim.source_kind.desc(), OriginClaim.asserted_by)
    ).all()
    order = {e.id: i for i, e in enumerate(mentions)}
    candidates = sorted(candidates, key=lambda c: (order.get(c.extraction_id, 0), -c.score))
    return CaseDetail(
        id=case.id,
        title=case.title,
        status=case.status,
        check_date=case.check_date,
        jurisdiction=case.jurisdiction,
        supplier=SupplierSummary.model_validate(case.supplier) if case.supplier else None,
        product=ProductSummary.model_validate(case.product) if case.product else None,
        documents=[
            DocumentSummary(**summary_fields(d)) for d in cases.case_documents(session, case)
        ],
        matches=[match_out(c) for c in candidates],
        unmatched=[mention_out(e) for e in mentions if e.id not in resolved],
        needs_review=[mention_out(e) for e in claims.needs_review(session, case)],
        claims=[claim_out(c) for c in claim_rows],
        analyzed_at=cases.last_analyzed(session, case),
    )


def get_case_or_404(session: Session, workspace: WorkspaceDep, case_id: uuid.UUID):
    case = cases.get_case(session, workspace.id, case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


# ---------------------------------------------------------------- routes


@router.get("/workspaces/{workspace_id}/cases", response_model=list[CaseSummary])
def list_cases(workspace: WorkspaceDep, session: SessionDep):
    out = []
    for case in cases.list_cases(session, workspace.id):
        candidates = session.scalars(
            select(EntityMatchCandidate.status).where(EntityMatchCandidate.case_id == case.id)
        ).all()
        claim_count = len(
            session.scalars(select(OriginClaim.id).where(OriginClaim.case_id == case.id)).all()
        )
        out.append(
            CaseSummary(
                id=case.id,
                title=case.title,
                status=case.status,
                check_date=case.check_date,
                supplier=SupplierSummary.model_validate(case.supplier) if case.supplier else None,
                product=ProductSummary.model_validate(case.product) if case.product else None,
                document_count=len(cases.case_documents(session, case)),
                pending_matches=sum(s == "pending" for s in candidates),
                claim_count=claim_count,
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
    )
    return detail_out(session, case)


@router.get("/workspaces/{workspace_id}/cases/{case_id}", response_model=CaseDetail)
def case_detail(workspace: WorkspaceDep, case_id: uuid.UUID, session: SessionDep):
    return detail_out(session, get_case_or_404(session, workspace, case_id))


@router.post("/workspaces/{workspace_id}/cases/{case_id}/documents", response_model=CaseDetail)
def attach_document(
    workspace: WorkspaceDep,
    case_id: uuid.UUID,
    body: AttachIn,
    session: SessionDep,
    actor: ActorDep,
):
    case = get_case_or_404(session, workspace, case_id)
    cases.attach_document(session, case, body.document_id, actor)
    return detail_out(session, case)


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
):
    case = get_case_or_404(session, workspace, case_id)
    cases.detach_document(session, case, document_id, actor)
    return detail_out(session, case)


@router.post("/workspaces/{workspace_id}/cases/{case_id}/analyze", response_model=AnalyzeOut)
def analyze_case(workspace: WorkspaceDep, case_id: uuid.UUID, session: SessionDep, actor: ActorDep):
    case = get_case_or_404(session, workspace, case_id)
    summary = cases.analyze(session, case, actor)
    return AnalyzeOut(
        new_candidates=summary["new_candidates"],
        claims=summary["claims"],
        evidence=summary["evidence"],
        contradictions=summary["contradictions"],
        case=detail_out(session, case),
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
