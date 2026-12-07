"""Shared route dependencies: database session, workspace, actor, language, LLM client."""

import uuid
from typing import Annotated

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Workspace
from app.db.session import get_session
from app.i18n import pick_locale
from app.llm.client import LLMClient, get_llm_client
from app.services import auth, workspaces

SessionDep = Annotated[Session, Depends(get_session)]


def require_sign_in(authorization: Annotated[str | None, Header()] = None) -> None:
    """Refuse the request (401) unless it carries a valid session token (D-032).

    Does nothing when no ACCESS_CODE is configured (local development).
    """
    settings = get_settings()
    if not settings.auth_required:
        return
    token = auth.bearer_token(authorization)
    if token is None or auth.read_token(settings.session_secret, token) is None:
        raise HTTPException(
            status_code=401,
            detail="Sign in to use this app.",
            headers={"WWW-Authenticate": "Bearer"},
        )


def current_actor() -> str:
    """Sign-in uses one shared access code (D-032), so every action is recorded as the
    demo analyst. Per-person accounts would put the signed-in user here (Stage 9)."""
    return workspaces.DEMO_USER_EMAIL


ActorDep = Annotated[str, Depends(current_actor)]


def get_ws(workspace_id: uuid.UUID, session: SessionDep) -> Workspace:
    workspace = workspaces.get_workspace(session, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return workspace


WorkspaceDep = Annotated[Workspace, Depends(get_ws)]


def request_locale(accept_language: Annotated[str | None, Header()] = None) -> str:
    """The language for text the backend writes ("en" or "es"), from Accept-Language.

    The frontend sends the language picked with the EN | ES switch (D-041)."""
    return pick_locale(accept_language)


LocaleDep = Annotated[str, Depends(request_locale)]


def llm_client() -> LLMClient:
    """The configured LLM client (NoLLM by default). Tests replace this dependency."""
    return get_llm_client()


LLMDep = Annotated[LLMClient, Depends(llm_client)]
