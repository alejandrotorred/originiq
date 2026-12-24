"""render.yaml (the Render Blueprint) stays free, safe and in step with the code (D-038)."""

import asyncio
from pathlib import Path

import yaml
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from app.config import Settings

ROOT = Path(__file__).resolve().parents[2]
SECRETS = {"DATABASE_URL", "ACCESS_CODE", "SESSION_SECRET"}


def service() -> dict:
    blueprint = yaml.safe_load((ROOT / "render.yaml").read_text(encoding="utf-8"))
    (only,) = blueprint["services"]
    return only


def env() -> dict[str, dict]:
    return {item["key"]: item for item in service()["envVars"]}


def test_free_plan_and_paths_that_exist():
    svc = service()
    assert svc["plan"] == "free"  # leaving it out means a paid plan
    assert svc["runtime"] == "python"
    backend = ROOT / svc["rootDir"]
    assert (backend / "uv.lock").exists()  # Render only adds uv when it sees this
    assert svc["startCommand"] == "sh scripts/start.sh"
    assert (backend / "scripts" / "start.sh").exists()
    assert svc["healthCheckPath"] == "/api/v1/health"


def test_secrets_are_never_written_in_the_file():
    variables = env()
    for key in SECRETS:
        item = variables[key]
        assert "value" not in item, key
        assert item.get("sync") is False or item.get("generateValue") is True, key


def test_every_setting_is_one_the_app_knows():
    known = {name.upper() for name in Settings.model_fields}
    host_only = {"PYTHON_VERSION", "FORWARDED_ALLOW_IPS"}  # read by Render / start.sh
    assert set(env()) - host_only <= known


def test_production_mode_and_python_version_match_the_project():
    variables = env()
    assert variables["APP_ENV"]["value"] == "production"
    assert variables["LLM_PROVIDER"]["value"] == "none"  # no paid calls
    local = (ROOT / "backend" / ".python-version").read_text().strip()
    assert str(variables["PYTHON_VERSION"]["value"]).startswith(local + ".")


async def client_seen_through_proxy(peer: str, forwarded_for: str) -> str:
    """Run one request through uvicorn's proxy-header middleware with the blueprint's
    FORWARDED_ALLOW_IPS and return the client address the app would see."""
    seen = {}

    async def app(scope, receive, send):
        seen["client"] = scope["client"][0]

    middleware = ProxyHeadersMiddleware(app, trusted_hosts=env()["FORWARDED_ALLOW_IPS"]["value"])
    scope = {
        "type": "http",
        "client": (peer, 5000),
        "headers": [(b"x-forwarded-for", forwarded_for.encode())],
    }
    await middleware(scope, None, None)
    return seen["client"]


def test_never_trust_every_peer():
    # With "*" uvicorn takes the left-most X-Forwarded-For entry, which visitors control.
    assert env()["FORWARDED_ALLOW_IPS"]["value"] != "*"


def test_spoofed_forwarded_for_is_ignored():
    # A visitor sends "X-Forwarded-For: 1.2.3.4"; Render's proxy (a private address)
    # appends the real address. The app must see the real one, not the forged one.
    seen = asyncio.run(client_seen_through_proxy("10.20.30.40", "1.2.3.4, 203.0.113.9"))
    assert seen == "203.0.113.9"


def test_forwarded_for_from_a_public_peer_is_not_trusted():
    # Someone reaching the app directly cannot choose their address with the header.
    seen = asyncio.run(client_seen_through_proxy("198.51.100.7", "203.0.113.9"))
    assert seen == "198.51.100.7"


def test_cloudflare_in_front_of_render_is_skipped():
    # Forged entry, real visitor, Cloudflare edge; the peer is Render's internal proxy.
    chain = "1.2.3.4, 203.0.113.9, 172.71.10.20"
    seen = asyncio.run(client_seen_through_proxy("10.20.30.40", chain))
    assert seen == "203.0.113.9"
