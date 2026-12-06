"""Route for "Reset demo data" (Flow D). Thin: the work is in services/demo.py."""

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.deps import ActorDep, SessionDep, WorkspaceDep
from app.config import get_settings
from app.services import demo

router = APIRouter(tags=["demo"])


class ResetOut(BaseModel):
    spreadsheets: int
    documents: int
    cases: int
    open_flags: int


@router.post("/workspaces/{workspace_id}/demo/reset", response_model=ResetOut)
def reset_demo(workspace: WorkspaceDep, session: SessionDep, actor: ActorDep):
    """Wipe and reload a demo workspace. Refused (403) for any non-demo workspace.

    No login exists yet (Stage 8): before the app is shared, this route must be
    limited to signed-in users and rate-limited.
    """
    return ResetOut(**demo.reset_demo(session, workspace, actor, get_settings().upload_dir))
