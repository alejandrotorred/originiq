"""Routes for the case narrative (Stage 6). Thin: the work is in services/narrative.py."""

import uuid

from fastapi import APIRouter

from app.api.cases import get_case_or_404
from app.api.deps import ActorDep, LLMDep, LocaleDep, SessionDep, WorkspaceDep
from app.db.models import Narrative
from app.i18n import DEFAULT_LOCALE
from app.schemas.narrative import NarrativeOut, NarrativeStateOut
from app.services import narrative

router = APIRouter(tags=["narrative"])


def narrative_out(row: Narrative, locale: str = DEFAULT_LOCALE) -> NarrativeOut:
    draft, evidence = narrative.localized_content(row, locale)
    return NarrativeOut(
        id=row.id,
        method=row.method,
        provider=row.provider,
        model=row.model,
        prompt_version=row.prompt_version,
        prompt_hash=row.prompt_hash,
        attempts=row.attempts,
        tokens_in=row.tokens_in,
        tokens_out=row.tokens_out,
        cost_estimate=row.cost_estimate,
        fallback_reason=row.fallback_reason,
        created_at=row.created_at,
        created_by=row.created_by,
        statements=draft.statements,
        insufficient_evidence=draft.insufficient_evidence,
        caveat=draft.caveat,
        evidence=evidence,
    )


def state_out(client, row: Narrative | None, locale: str = DEFAULT_LOCALE) -> NarrativeStateOut:
    return NarrativeStateOut(
        llm_provider=client.provider,
        llm_available=client.available,
        llm_unavailable_reason=client.unavailable_reason,
        narrative=narrative_out(row, locale) if row else None,
    )


@router.get(
    "/workspaces/{workspace_id}/cases/{case_id}/narrative", response_model=NarrativeStateOut
)
def get_narrative(
    workspace: WorkspaceDep,
    case_id: uuid.UUID,
    session: SessionDep,
    client: LLMDep,
    locale: LocaleDep,
):
    case = get_case_or_404(session, workspace, case_id)
    return state_out(client, narrative.latest(session, case), locale)


@router.post(
    "/workspaces/{workspace_id}/cases/{case_id}/narrative", response_model=NarrativeStateOut
)
def generate_narrative(
    workspace: WorkspaceDep,
    case_id: uuid.UUID,
    session: SessionDep,
    client: LLMDep,
    actor: ActorDep,
    locale: LocaleDep,
):
    case = get_case_or_404(session, workspace, case_id)
    row = narrative.generate_for_case(session, case, client, actor)
    return state_out(client, row, locale)
