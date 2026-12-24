"""Rate limits per client and bucket (D-033)."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app
from app.middleware import add_middleware
from app.services.rate_limit import RateLimiter, bucket_for, client_key


@pytest.mark.parametrize(
    ("method", "path", "bucket"),
    [
        ("POST", "/api/v1/auth/session", "sign_in"),
        ("GET", "/api/v1/auth/session", "default"),
        ("POST", "/api/v1/workspaces/w/imports", "heavy"),
        ("POST", "/api/v1/workspaces/w/documents", "heavy"),
        ("POST", "/api/v1/workspaces/w/cases/c/analyze", "heavy"),
        ("POST", "/api/v1/workspaces/w/cases/c/narrative", "heavy"),
        ("POST", "/api/v1/workspaces/w/demo/reset", "heavy"),
        ("GET", "/api/v1/workspaces/w/documents", "default"),
        ("POST", "/api/v1/workspaces/w/flags/f/decision", "default"),
    ],
)
def test_bucket_for(method, path, bucket):
    assert bucket_for(method, path) == bucket


class FakeClock:
    def __init__(self, now: float = 0.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


def test_limit_resets_with_the_next_window():
    clock = FakeClock(10)
    limiter = RateLimiter(limits={"default": 2}, clock=clock)
    assert limiter.check("a", "default").allowed
    assert limiter.check("a", "default").allowed
    refused = limiter.check("a", "default")
    assert not refused.allowed
    assert refused.retry_after == 51  # 60 - 10, rounded up
    clock.now = 61
    assert limiter.check("a", "default").allowed


def test_clients_and_buckets_are_counted_apart():
    limiter = RateLimiter(limits={"default": 1, "heavy": 1}, clock=FakeClock())
    assert limiter.check("a", "default").allowed
    assert limiter.check("b", "default").allowed
    assert limiter.check("a", "heavy").allowed
    assert not limiter.check("a", "default").allowed


def test_old_windows_are_cleaned_up(monkeypatch):
    import app.services.rate_limit as rl

    monkeypatch.setattr(rl, "CLEANUP_AT", 3)
    clock = FakeClock(0)
    limiter = RateLimiter(limits={"default": 5}, clock=clock)
    for client in "abc":
        limiter.check(client, "default")
    clock.now = 120
    limiter.check("d", "default")
    assert set(limiter._counts) == {("d", "default")}


@pytest.fixture
def limited_client(monkeypatch) -> TestClient:
    settings = get_settings()
    monkeypatch.setattr(settings, "rate_limits_enabled", True)
    monkeypatch.setattr(settings, "rate_limit_default", 3)
    monkeypatch.setattr(settings, "rate_limit_sign_in", 2)
    return TestClient(create_app())


def test_middleware_answers_429_with_standard_shape(limited_client):
    for _ in range(3):
        assert limited_client.get("/api/v1/auth/session").status_code == 200
    res = limited_client.get("/api/v1/auth/session")
    assert res.status_code == 429
    assert int(res.headers["Retry-After"]) > 0
    assert res.headers["X-Request-ID"]
    assert res.json()["error"]["code"] == "rate_limited"


def test_sign_in_has_its_own_smaller_limit(limited_client):
    for _ in range(2):
        limited_client.post("/api/v1/auth/session", json={"code": "x"})
    res = limited_client.post("/api/v1/auth/session", json={"code": "x"})
    assert res.status_code == 429


def test_health_is_never_limited(limited_client):
    for _ in range(6):
        assert limited_client.get("/api/v1/health").status_code == 200


def test_429_carries_cors_headers(monkeypatch, limited_client):
    origin = get_settings().cors_origin_list[0]
    for _ in range(3):
        limited_client.get("/api/v1/auth/session", headers={"Origin": origin})
    res = limited_client.get("/api/v1/auth/session", headers={"Origin": origin})
    assert res.status_code == 429
    assert res.headers["access-control-allow-origin"] == origin


@pytest.mark.parametrize(
    ("host", "key"),
    [
        ("203.0.113.7", "203.0.113.7"),
        ("2001:db8:1:2:aaaa::1", "2001:db8:1:2::/64"),
        ("2001:db8:1:2:ffff:ffff:ffff:ffff", "2001:db8:1:2::/64"),  # same /64, same key
        ("2001:db8:1:3::1", "2001:db8:1:3::/64"),
        ("::ffff:203.0.113.7", "203.0.113.7"),
        ("testclient", "testclient"),
        (None, "unknown"),
    ],
)
def test_client_key_groups_ipv6_by_64(host, key):
    assert client_key(host) == key


@pytest.mark.parametrize(("header", "expected"), [("CF-Connecting-IP", 200), ("", 429)])
def test_client_ip_header_is_used_only_when_configured(header, expected):
    app = FastAPI()
    app.get("/x")(lambda: {})
    add_middleware(app, RateLimiter(limits={"default": 1}), header)
    client = TestClient(app)
    client.get("/x", headers={"CF-Connecting-IP": "203.0.113.1"})
    second = client.get("/x", headers={"CF-Connecting-IP": "203.0.113.2"})
    assert second.status_code == expected
