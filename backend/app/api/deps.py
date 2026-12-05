"""Shared route dependencies: database session, current workspace, current actor."""

import uuid
from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.models import Workspace
from app.db.session import get_session
from app.services import workspaces

SessionDep = Annotated[Session, Depends(get_session)]


def current_actor() -> str:
    """No login until Stage 8: every action is recorded as the demo analyst."""
    return workspaces.DEMO_USER_EMAIL


ActorDep = Annotated[str, Depends(current_actor)]


def get_ws(workspace_id: uuid.UUID, session: SessionDep) -> Workspace:
    workspace = workspaces.get_workspace(session, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return workspace


WorkspaceDep = Annotated[Workspace, Depends(get_ws)]
