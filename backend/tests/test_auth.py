"""Sign-in with a shared access code and signed session tokens (D-032)."""

import logging

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, access_code_looks_random, check_production_settings, get_settings
from app.main import create_app
from app.services import auth

SECRET = "s" * 40
CODE = "demo-code-1234567890"


# ------------------------------------------------------------------ tokens


def test_token_round_trip():
    issued = auth.issue_token(SECRET, hours=1, now=1000)
    assert issued.expires_at == 1000 + 3600
    assert auth.read_token(SECRET, issued.token, now=1001) == auth.DEMO_SUBJECT


def test_token_expires():
    issued = auth.issue_token(SECRET, hours=1, now=1000)
    assert auth.read_token(SECRET, issued.token, now=1000 + 3600) is None


def test_token_with_other_secret_is_refused():
    issued = auth.issue_token(SECRET, hours=1)
    assert auth.read_token("x" * 40, issued.token) is None


def test_changed_payload_is_refused():
    # Try to push the expiry far into the future without the secret.
    good = auth.issue_token(SECRET, hours=1, now=1000)
    forged = auth.issue_token("x" * 40, hours=10_000, now=1000)
    mixed = forged.token.split(".")[0] + "." + good.token.split(".")[1]
    assert auth.read_token(SECRET, mixed, now=1001) is None


@pytest.mark.parametrize("token", ["", "abc", "a.b.c", "!!!.???", ".", "a."])
def test_malformed_tokens_are_refused(token):
    assert auth.read_token(SECRET, token) is None


def test_empty_secret_refuses_everything():
    issued = auth.issue_token(SECRET, hours=1)
    assert auth.read_token("", issued.token) is None


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        ("Bearer abc", "abc"),
        ("bearer abc", "abc"),
        ("Basic abc", None),
        ("Bearer ", None),
        (None, None),
    ],
)
def test_bearer_header_parsing(header, expected):
    assert auth.bearer_token(header) == expected


def test_code_matches():
    assert auth.code_matches(CODE, CODE)
    assert not auth.code_matches(CODE, CODE + "x")
    assert not auth.code_matches("", "")  # no configured code never matches


# ------------------------------------------------------------------ API


@pytest.fixture
def signed_in_app(monkeypatch) -> TestClient:
    settings = get_settings()
    monkeypatch.setattr(settings, "access_code", CODE)
    monkeypatch.setattr(settings, "session_secret", SECRET)
    return TestClient(create_app())


def test_without_access_code_no_sign_in_is_needed():
    body = TestClient(create_app()).get("/api/v1/auth/session").json()
    assert body == {"auth_required": False, "signed_in": True, "token": None, "expires_at": None}


def test_routes_refuse_requests_without_token(signed_in_app):
    res = signed_in_app.get("/api/v1/workspaces")
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "http_401"
    assert res.headers["WWW-Authenticate"] == "Bearer"
    # A made-up token is no better.
    res = signed_in_app.get("/api/v1/workspaces", headers={"Authorization": "Bearer nope.nope"})
    assert res.status_code == 401


def test_demo_reset_needs_sign_in(signed_in_app):
    res = signed_in_app.post("/api/v1/workspaces/00000000-0000-0000-0000-000000000000/demo/reset")
    assert res.status_code == 401


def test_health_stays_open(signed_in_app):
    assert signed_in_app.get("/api/v1/health").status_code == 200


def test_wrong_code_is_refused(signed_in_app):
    res = signed_in_app.post("/api/v1/auth/session", json={"code": "guess"})
    assert res.status_code == 401
    assert "token" not in res.text.lower() or res.json().get("token") is None


def test_sign_in_then_use_token(signed_in_app):
    res = signed_in_app.post("/api/v1/auth/session", json={"code": CODE})
    assert res.status_code == 200
    body = res.json()
    assert body["signed_in"] is True and body["token"]
    headers = {"Authorization": f"Bearer {body['token']}"}
    status = signed_in_app.get("/api/v1/auth/session", headers=headers).json()
    assert status == {"auth_required": True, "signed_in": True, "token": None, "expires_at": None}
    # The token gets past the sign-in check (the route itself may still 404).
    res = signed_in_app.get(
        "/api/v1/workspaces/00000000-0000-0000-0000-000000000000/cases", headers=headers
    )
    assert res.status_code != 401


def test_expired_token_is_refused(signed_in_app):
    old = auth.issue_token(SECRET, hours=1, now=0).token
    res = signed_in_app.get("/api/v1/workspaces", headers={"Authorization": f"Bearer {old}"})
    assert res.status_code == 401


# ------------------------------------------------------------------ production guard


def test_development_settings_need_nothing():
    assert check_production_settings(Settings(app_env="development", access_code="")) == []


def test_production_needs_code_secret_limits_and_real_origin():
    problems = check_production_settings(
        Settings(
            app_env="production",
            access_code="",
            session_secret="short",
            rate_limits_enabled=False,
            cors_origins="http://localhost:3000",
        )
    )
    assert len(problems) == 4


def test_production_with_good_settings_passes():
    settings = Settings(
        app_env="production",
        access_code=CODE,
        session_secret=SECRET,
        rate_limits_enabled=True,
        cors_origins="https://originiq.example.org",
    )
    assert check_production_settings(settings) == []


def test_unsafe_production_app_does_not_start(monkeypatch):
    monkeypatch.setattr(get_settings(), "app_env", "production")
    with pytest.raises(RuntimeError, match="ACCESS_CODE"):
        create_app()


def test_any_unknown_environment_name_counts_as_production(monkeypatch):
    monkeypatch.setattr(get_settings(), "app_env", "prod")  # a typo still fails closed
    with pytest.raises(RuntimeError):
        create_app()


def test_short_access_code_is_refused_in_production():
    settings = Settings(
        app_env="production",
        access_code="eight-ch",
        session_secret=SECRET,
        cors_origins="https://originiq.example.org",
    )
    assert any("ACCESS_CODE" in p for p in check_production_settings(settings))


def test_wrong_codes_never_block_the_right_code(monkeypatch):
    # No shared lockout: wrong codes from others cannot keep a visitor out.
    settings = get_settings()
    monkeypatch.setattr(settings, "access_code", CODE)
    monkeypatch.setattr(settings, "session_secret", SECRET)
    client = TestClient(create_app())
    for _ in range(50):
        assert client.post("/api/v1/auth/session", json={"code": "guess"}).status_code == 401
    assert client.post("/api/v1/auth/session", json={"code": CODE}).status_code == 200


def test_wrong_code_is_logged_without_the_code(monkeypatch, caplog):
    settings = get_settings()
    monkeypatch.setattr(settings, "access_code", CODE)
    monkeypatch.setattr(settings, "session_secret", SECRET)
    logger = logging.getLogger("originiq.auth")
    monkeypatch.setattr(logger, "propagate", True)
    with caplog.at_level(logging.WARNING, logger="originiq.auth"):
        TestClient(create_app()).post("/api/v1/auth/session", json={"code": "guess-xyz"})
    assert "wrong access code" in caplog.text
    assert "guess-xyz" not in caplog.text


@pytest.mark.parametrize(
    ("code", "ok"),
    [
        ("Xq7-pL2mZ9rT4vBw", True),  # like secrets.token_urlsafe output
        ("demo-code-1234567890", True),
        ("aaaaaaaaaaaaaaaa", False),  # one character repeated
        ("passwordpassword", False),  # few different characters, letters only
        ("abcdefghijklmnop", False),  # only lowercase
        ("Ab1-short", False),  # too short
    ],
)
def test_access_code_must_look_generated(code, ok):
    assert access_code_looks_random(code) is ok
