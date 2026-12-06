"""Shared-access-code sign-in with signed, expiring session tokens (D-032).

How it works:
1. The owner sets ACCESS_CODE and SESSION_SECRET as environment variables.
2. A visitor types the access code. If it matches, the server returns a token:
       base64url(payload JSON) + "." + base64url(HMAC-SHA256(secret, payload))
   The payload holds who signed in ("sub") and when the token expires ("exp").
3. The browser sends the token back as "Authorization: Bearer <token>". The server
   recomputes the HMAC; a changed payload or a wrong secret gives a different
   signature, so a token cannot be forged or extended without the secret.

Why not a user table yet: the deployed app is a portfolio demo with synthetic data
and one shared role. Per-person accounts and roles are Stage 9. Changing
SESSION_SECRET signs everybody out at once.

Comparisons use hmac.compare_digest so their timing does not leak how many
characters matched.
"""

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass

TOKEN_VERSION = 1
DEMO_SUBJECT = "demo-analyst"


@dataclass(frozen=True)
class SessionToken:
    token: str
    subject: str
    expires_at: int  # Unix seconds


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(secret: str, payload: str) -> str:
    mac = hmac.new(secret.encode("utf-8"), payload.encode("ascii"), hashlib.sha256)
    return _b64(mac.digest())


def code_matches(expected: str, given: str) -> bool:
    if not expected:
        return False
    return hmac.compare_digest(expected.encode("utf-8"), given.encode("utf-8"))


def issue_token(secret: str, hours: float, now: float | None = None) -> SessionToken:
    now = time.time() if now is None else now
    expires_at = int(now + hours * 3600)
    body = {"v": TOKEN_VERSION, "sub": DEMO_SUBJECT, "exp": expires_at}
    payload = _b64(json.dumps(body, separators=(",", ":")).encode("utf-8"))
    return SessionToken(f"{payload}.{_sign(secret, payload)}", DEMO_SUBJECT, expires_at)


def read_token(secret: str, token: str, now: float | None = None) -> str | None:
    """The token's subject if the signature is right and it has not expired, else None."""
    if not secret or token.count(".") != 1:
        return None
    payload, signature = token.split(".")
    if not hmac.compare_digest(_sign(secret, payload), signature):
        return None
    try:
        body = json.loads(_unb64(payload))
    except ValueError:
        return None
    if not isinstance(body, dict) or body.get("v") != TOKEN_VERSION:
        return None
    expires_at = body.get("exp")
    now = time.time() if now is None else now
    if not isinstance(expires_at, int) or expires_at <= now:
        return None
    subject = body.get("sub")
    return subject if isinstance(subject, str) else None


def bearer_token(header: str | None) -> str | None:
    if not header:
        return None
    scheme, _, value = header.partition(" ")
    if scheme.lower() != "bearer":
        return None
    return value.strip() or None
