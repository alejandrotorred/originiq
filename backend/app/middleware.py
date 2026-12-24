"""Request middleware: request ids, JSON access logs, safe 500s, security headers,
rate limits (D-033, D-034).

Every response carries an X-Request-ID header. The same id is in that request's log
line and in the body of a 500 error, so a visitor's error report can be matched to
the server log without exposing the stack trace to them.

What is logged per request: time, level, request id, method, route template (for
example /api/v1/workspaces/{workspace_id}/cases), status and duration. Not logged:
query strings, bodies, headers, tokens, access codes or client addresses.
Successful health checks are not logged either: the host calls them every few seconds
and they would bury the real requests.
"""

import json
import logging
import re
import sys
import time
import traceback
import uuid
from datetime import UTC, datetime

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from app.i18n import error_text, pick_locale
from app.services.rate_limit import RateLimiter, bucket_for, client_key

logger = logging.getLogger("originiq.request")
SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9-]{8,64}$")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
}


class JsonFormatter(logging.Formatter):
    """One JSON object per line: easy to search in a host's log viewer."""

    def format(self, record: logging.LogRecord) -> str:
        line = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        line.update(getattr(record, "fields", {}))
        if record.exc_info:
            line["error"] = "".join(traceback.format_exception(*record.exc_info))
        return json.dumps(line, default=str)


def configure_logging() -> None:
    """Send "originiq.*" logs to stdout as JSON (hosts collect stdout)."""
    root = logging.getLogger("originiq")
    if any(isinstance(h.formatter, JsonFormatter) for h in root.handlers):
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    root.propagate = False


def error_body(
    code: str, message: str, details: object | None = None, request: Request | None = None
) -> dict:
    """The standard error shape. With the request, the message follows its
    Accept-Language (English or Spanish, D-041); the code never changes."""
    if request is not None:
        message = error_text(message, pick_locale(request.headers.get("accept-language")))
    return {"error": {"code": code, "message": message, "details": details or {}}}


def _route_template(request: Request) -> str:
    """The path with ids put back as {names}, so log lines group by route and do not
    hold ids. Built from the matched path parameters (works for any router layout)."""
    if request.scope.get("route") is None:
        return "(no route)"
    parts = request.url.path.split("/")
    names = {str(value): name for name, value in request.path_params.items()}
    return "/".join("{" + names[p] + "}" if p in names else p for p in parts)


class RequestLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        incoming = request.headers.get("x-request-id", "")
        request_id = incoming if SAFE_REQUEST_ID.match(incoming) else uuid.uuid4().hex
        request.state.request_id = request_id
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            # Any error no handler caught: log the stack, answer with the standard shape.
            logger.exception(
                "unhandled error",
                extra={"fields": {"request_id": request_id, "path": _route_template(request)}},
            )
            response = JSONResponse(
                status_code=500,
                content=error_body(
                    "internal_error",
                    "Something went wrong on the server.",
                    {"request_id": request_id},
                    request,
                ),
            )
        duration_ms = round((time.perf_counter() - started) * 1000, 1)
        response.headers["X-Request-ID"] = request_id
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        if request.url.path.endswith("/health") and response.status_code == 200:
            return response
        logger.info(
            "request",
            extra={
                "fields": {
                    "request_id": request_id,
                    "method": request.method,
                    "path": _route_template(request),
                    "status": response.status_code,
                    "duration_ms": duration_ms,
                }
            },
        )
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, limiter: RateLimiter, client_ip_header: str = "") -> None:
        super().__init__(app)
        self.limiter = limiter
        self.client_ip_header = client_ip_header

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.method == "OPTIONS" or request.url.path.endswith("/health"):
            return await call_next(request)
        host = request.client.host if request.client else None
        if self.client_ip_header:  # set only when the host's edge always writes it
            host = request.headers.get(self.client_ip_header) or host
        client = client_key(host)
        bucket = bucket_for(request.method, request.url.path)
        decision = self.limiter.check(client, bucket)
        if not decision.allowed:
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": str(decision.retry_after)},
                content=error_body(
                    "rate_limited",
                    "Too many requests. Please wait a moment and try again.",
                    {"retry_after_seconds": decision.retry_after},
                    request,
                ),
            )
        return await call_next(request)


def add_middleware(app: FastAPI, limiter: RateLimiter | None, client_ip_header: str = "") -> None:
    """Order matters: Starlette runs the last-added middleware first."""
    if limiter is not None:
        app.add_middleware(
            RateLimitMiddleware, limiter=limiter, client_ip_header=client_ip_header
        )
    app.add_middleware(RequestLogMiddleware)
