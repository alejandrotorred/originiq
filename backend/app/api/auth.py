"""Sign-in routes (D-032). Thin: token logic is in services/auth.py."""

from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

from app.config import get_settings
from app.services import auth

router = APIRouter(tags=["auth"])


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
def sign_in(body: SignInIn, request: Request) -> SessionOut:
    """Swap the shared access code for a session token.

    Rate-limited per client (D-033) and, for wrong codes, for all clients together.
    """
    settings = get_settings()
    if not settings.auth_required:
        return SessionOut(auth_required=False, signed_in=True)
    failures = request.app.state.failed_sign_ins
    paused = failures.blocked()
    if not paused.allowed:
        raise HTTPException(
            status_code=429,
            detail="Too many wrong access codes. Sign-in is paused for a moment.",
            headers={"Retry-After": str(paused.retry_after)},
        )
    if not auth.code_matches(settings.access_code, body.code):
        failures.record_failure()
        # Same answer for every wrong code; the code itself is never logged.
        raise HTTPException(status_code=401, detail="The access code is not right.")
    issued = auth.issue_token(settings.session_secret, settings.session_hours)
    return SessionOut(
        auth_required=True, signed_in=True, token=issued.token, expires_at=issued.expires_at
    )
