"""Workspaces and the demo workspace/user (there is no login until Stage 8)."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AppUser, Workspace

DEMO_WORKSPACE_NAME = "Demo workspace"
DEMO_USER_EMAIL = "analyst@demo.invalid"  # .invalid is a reserved, never-real domain


def list_workspaces(session: Session) -> list[Workspace]:
    return list(session.scalars(select(Workspace).order_by(Workspace.created_at)))


def get_workspace(session: Session, workspace_id: uuid.UUID) -> Workspace | None:
    return session.get(Workspace, workspace_id)


def ensure_demo_workspace(session: Session) -> Workspace:
    """Create the demo workspace and demo analyst if they do not exist (safe to re-run)."""
    workspace = session.scalar(select(Workspace).where(Workspace.name == DEMO_WORKSPACE_NAME))
    if workspace is None:
        workspace = Workspace(name=DEMO_WORKSPACE_NAME, is_demo=True)
        session.add(workspace)
        session.flush()
    if session.scalar(select(AppUser).where(AppUser.email == DEMO_USER_EMAIL)) is None:
        session.add(
            AppUser(workspace_id=workspace.id, email=DEMO_USER_EMAIL, display_name="Demo Analyst")
        )
    session.commit()
    return workspace
