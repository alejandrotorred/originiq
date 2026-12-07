"""Request ids, JSON logs, safe 500 errors and security headers (D-034)."""

import json
import logging

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.middleware import JsonFormatter


class ListHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []
        self.setFormatter(JsonFormatter())

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(self.format(record))


@pytest.fixture
def log_lines():
    handler = ListHandler()
    logger = logging.getLogger("originiq.request")
    logger.addHandler(handler)
    yield handler.lines
    logger.removeHandler(handler)


def make_client() -> TestClient:
    app = create_app()

    @app.get("/api/v1/boom")
    def boom(secret: str = ""):
        raise RuntimeError("database password is hunter2")

    return TestClient(app)


def test_every_response_has_request_id_and_security_headers():
    res = make_client().get("/api/v1/auth/session")
    assert len(res.headers["X-Request-ID"]) == 32
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
    assert res.headers["Referrer-Policy"] == "no-referrer"


def test_safe_incoming_request_id_is_kept_unsafe_one_replaced():
    client = make_client()
    kept = client.get("/api/v1/auth/session", headers={"X-Request-ID": "abc-12345678"})
    assert kept.headers["X-Request-ID"] == "abc-12345678"
    replaced = client.get("/api/v1/auth/session", headers={"X-Request-ID": "<script>x</script>"})
    assert replaced.headers["X-Request-ID"] != "<script>x</script>"


def test_log_line_is_json_with_route_template_and_no_query(log_lines):
    make_client().get("/api/v1/auth/session?code=topsecret")
    line = json.loads(log_lines[-1])
    assert line["message"] == "request"
    assert line["method"] == "GET"
    assert line["path"] == "/api/v1/auth/session"
    assert line["status"] == 200
    assert isinstance(line["duration_ms"], float)
    assert "topsecret" not in log_lines[-1]


def test_successful_health_checks_are_not_logged(log_lines):
    # The host polls /health every few seconds; those lines would bury real requests.
    client = make_client()
    client.get("/api/v1/health")
    assert log_lines == []
    client.get("/api/v1/auth/session")
    assert len(log_lines) == 1


def test_log_path_hides_ids(log_lines):
    ws = "00000000-0000-0000-0000-000000000000"
    make_client().get(f"/api/v1/workspaces/{ws}/cases")
    line = json.loads(log_lines[-1])
    assert line["path"] == "/api/v1/workspaces/{workspace_id}/cases"


def test_unhandled_error_is_a_standard_500_without_details(log_lines):
    res = make_client().get("/api/v1/boom?secret=abc")
    assert res.status_code == 500
    body = res.json()
    assert body["error"]["code"] == "internal_error"
    assert body["error"]["details"]["request_id"] == res.headers["X-Request-ID"]
    assert "hunter2" not in res.text  # the stack trace stays in the log
    error_line = json.loads(next(x for x in log_lines if "unhandled error" in x))
    assert error_line["request_id"] == res.headers["X-Request-ID"]
    assert "RuntimeError" in error_line["error"]


def test_report_keeps_its_own_strict_headers():
    # setdefault must not overwrite headers a route already set.
    from starlette.responses import PlainTextResponse

    app = create_app()

    @app.get("/api/v1/custom")
    def custom():
        return PlainTextResponse("x", headers={"Referrer-Policy": "same-origin"})

    res = TestClient(app).get("/api/v1/custom")
    assert res.headers["Referrer-Policy"] == "same-origin"


def test_docs_are_hidden_outside_development(monkeypatch):
    from app.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "access_code", "a-long-code-1234567")
    monkeypatch.setattr(settings, "session_secret", "s" * 40)
    monkeypatch.setattr(settings, "rate_limits_enabled", True)
    monkeypatch.setattr(settings, "cors_origins", "https://originiq.example.org")
    client = TestClient(create_app())
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
    assert client.get("/api/v1/health").status_code == 200
