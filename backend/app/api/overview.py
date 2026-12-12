"""Route for the "Today" home screen. Thin: the work is in services/overview.py."""

import uuid
from datetime import date, datetime
from typing import Literal

from fastapi import APIRouter

from app.api.deps import LocaleDep, SessionDep, WorkspaceDep
from app.schemas.catalog import ORM
from app.services import overview

router = APIRouter(tags=["overview"])

NextStep = Literal[
    "add_documents", "review_fields", "analyse", "review_flags", "waiting_for_info", "report"
]


class CaseTodoOut(ORM):
    id: uuid.UUID
    title: str
    next_step: NextStep
    open_flags: int
    unreviewed_flags: int
    pending_fields: int
    pending_matches: int
    top_severity: str | None
    period_start: date | None = None
    period_end: date | None = None
    waiting_flags: int = 0
    waiting_rules: list[str] = []
    waiting_since: datetime | None = None
    waiting_asked_at: datetime | None = None
    supplier_id: uuid.UUID | None = None
    supplier_name: str | None = None


class DocumentTodoOut(ORM):
    id: uuid.UUID
    file_name: str
    pending_fields: int
    case_id: uuid.UUID | None


class SnapshotSourceOut(ORM):
    document_id: uuid.UUID | None
    doc_type: str | None
    file_name: str | None
    value: str
    value_as_printed: str | None
    conflict: bool


class SnapshotFlagOut(ORM):
    id: uuid.UUID
    rule_id: str
    severity: str
    title: str


class DemoSnapshotOut(ORM):
    case_id: uuid.UUID
    question: str
    sources: list[SnapshotSourceOut]
    flag: SnapshotFlagOut | None


class OverviewOut(ORM):
    suppliers: int
    products: int
    imports: int
    documents: int
    cases: int
    open_flags: int
    flags_by_severity: dict[str, int]
    fields_to_review: int
    cases_todo: list[CaseTodoOut]
    documents_todo: list[DocumentTodoOut]
    checklist: dict[str, int]
    demo_case_id: uuid.UUID | None
    demo_snapshot: DemoSnapshotOut | None = None


@router.get("/workspaces/{workspace_id}/overview", response_model=OverviewOut)
def workspace_overview(workspace: WorkspaceDep, session: SessionDep, locale: LocaleDep):
    """Counts for the workspace, one suggested next step per case, and the demo snapshot."""
    return OverviewOut.model_validate(overview.build_overview(session, workspace.id, locale=locale))
