"""Sign-in routes (D-032). Thin: token logic is in services/auth.py."""

import logging
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from app.config import get_settings
from app.services import auth

router = APIRouter(tags=["auth"])
logger = logging.getLogger("originiq.auth")


class SignInIn(BaseModel):
    code: str = Field(min_length=1, max_length=200)


class SessionOut(BaseModel):
    auth_required: bool
    signed_in: bool
    token: str | None = None
    expires_at: int | None = None


@router.get("/auth/session", response_model=SessionOut)
def session_status(authorization: Annotated[str | None, Header()] = None) -> SessionOut:
    """Tell the frontend whether sign-in is needed and whether its token still works."""
    settings = get_settings()
    if not settings.auth_required:
        return SessionOut(auth_required=False, signed_in=True)
    token = auth.bearer_token(authorization)
    valid = token is not None and auth.read_token(settings.session_secret, token) is not None
    return SessionOut(auth_required=True, signed_in=valid)


@router.post("/auth/session", response_model=SessionOut)
def sign_in(body: SignInIn) -> SessionOut:
    """Swap the shared access code for a session token. Rate-limited per client (D-033)."""
    settings = get_settings()
    if not settings.auth_required:
        return SessionOut(auth_required=False, signed_in=True)
    if not auth.code_matches(settings.access_code, body.code):
        # A warning per wrong code makes guessing visible in the logs. Same answer for
        # every wrong code; the code itself is never logged.
        logger.warning("wrong access code")
        raise HTTPException(status_code=401, detail="The access code is not right.")
    issued = auth.issue_token(settings.session_secret, settings.session_hours)
    return SessionOut(
        auth_required=True, signed_in=True, token=issued.token, expires_at=issued.expires_at
    )
