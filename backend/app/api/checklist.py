"""Routes for the document checklist and the chase list (Stage 9.1-9.2, D-043).

Thin: the work is in services/checklist.py. `on` (a date) lets a person, or a test,
see the list as it would look on another day; it defaults to today.
"""

import uuid
from datetime import date, datetime
from typing import Literal

from fastapi import APIRouter, Response
from pydantic import BaseModel, Field

from app.api.deps import ActorDep, LocaleDep, SessionDep, WorkspaceDep
from app.schemas.catalog import ORM
from app.services import checklist

router = APIRouter(tags=["checklist"])

DocType = Literal[
    "invoice",
    "origin_declaration",
    "origin_certificate",
    "tech_sheet",
    "bom",
    "packing_list",
    "other",
]
Status = Literal["expired", "missing", "due_soon", "no_end_date", "ok"]


class ChecklistItemOut(ORM):
    id: uuid.UUID
    supplier_id: uuid.UUID
    supplier_code: str
    supplier_name: str
    product_id: uuid.UUID | None
    product_sku: str | None
    product_name: str | None
    doc_type: DocType
    note: str | None
    status: Status
    document_id: uuid.UUID | None
    document_name: str | None
    case_id: uuid.UUID | None
    valid_to: date | None
    valid_to_checked: bool
    days_left: int | None
    last_requested_at: datetime | None


class ChecklistOut(ORM):
    on: date
    due_soon_days: int
    counts: dict[Status, int]
    items: list[ChecklistItemOut]


class RequirementIn(BaseModel):
    supplier_id: uuid.UUID
    product_id: uuid.UUID | None = None
    doc_type: DocType
    note: str | None = Field(default=None, max_length=500)


class RequirementOut(ORM):
    id: uuid.UUID
    supplier_id: uuid.UUID
    product_id: uuid.UUID | None
    doc_type: DocType
    note: str | None


class InfoRequestOut(BaseModel):
    """One question from an open "needs more information" flag (D-057)."""

    flag_id: uuid.UUID
    case_id: uuid.UUID
    case_title: str
    rule_id: str
    line: str  # the email line, in the asked language
    asked_at: datetime | None


class ChaseSupplierOut(ORM):
    supplier_id: uuid.UUID
    supplier_code: str
    supplier_name: str
    items: list[ChecklistItemOut]
    asked_at: datetime | None
    subject: str
    body: str
    requests: list[InfoRequestOut] = []


class ChaseOut(BaseModel):
    on: date
    suppliers: list[ChaseSupplierOut]


class RequestedOut(BaseModel):
    marked: int


@router.get("/workspaces/{workspace_id}/checklist", response_model=ChecklistOut)
def get_checklist(workspace: WorkspaceDep, session: SessionDep, on: date | None = None):
    """Every required document with its status: expired, missing, due soon, no end
    date or OK."""
    return ChecklistOut.model_validate(
        checklist.build_checklist(session, workspace.id, on or date.today())
    )


@router.post(
    "/workspaces/{workspace_id}/requirements", response_model=RequirementOut, status_code=201
)
def add_requirement(
    body: RequirementIn, workspace: WorkspaceDep, session: SessionDep, actor: ActorDep
):
    """Add a document the workspace needs from a supplier (optionally for one product)."""
    req = checklist.add_requirement(
        session,
        workspace.id,
        actor,
        supplier_id=body.supplier_id,
        product_id=body.product_id,
        doc_type=body.doc_type,
        note=body.note,
    )
    return RequirementOut.model_validate(req)


@router.delete("/workspaces/{workspace_id}/requirements/{requirement_id}", status_code=204)
def remove_requirement(
    requirement_id: uuid.UUID, workspace: WorkspaceDep, session: SessionDep, actor: ActorDep
):
    """Take a document off the list (audited)."""
    checklist.remove_requirement(session, workspace.id, requirement_id, actor)
    return Response(status_code=204)


@router.get("/workspaces/{workspace_id}/chase", response_model=ChaseOut)
def get_chase_list(
    workspace: WorkspaceDep, session: SessionDep, locale: LocaleDep, on: date | None = None
):
    """Suppliers to ask for documents, each with an email draft in the asked language.
    The app never sends email; the person copies the draft."""
    day = on or date.today()
    suppliers = checklist.build_chase_list(session, workspace.id, day, locale)
    return ChaseOut(on=day, suppliers=[chase_out(s, locale) for s in suppliers])


def chase_out(s: checklist.ChaseSupplier, locale: str) -> ChaseSupplierOut:
    """One supplier's chase entry; question lines rendered in the asked language."""
    requests = [
        InfoRequestOut(
            flag_id=r.flag_id,
            case_id=r.case_id,
            case_title=r.case_title,
            rule_id=r.rule_id,
            line=r.line.render(locale),
            asked_at=r.asked_at,
        )
        for r in s.requests
    ]
    return ChaseSupplierOut.model_validate({**vars(s), "requests": requests})


@router.post(
    "/workspaces/{workspace_id}/chase/{supplier_id}/requested", response_model=RequestedOut
)
def mark_requested(
    supplier_id: uuid.UUID,
    workspace: WorkspaceDep,
    session: SessionDep,
    actor: ActorDep,
    on: date | None = None,
):
    """Note that the person asked this supplier for everything on its chase list."""
    marked = checklist.mark_requested(session, workspace.id, supplier_id, actor, on or date.today())
    return RequestedOut(marked=marked)
