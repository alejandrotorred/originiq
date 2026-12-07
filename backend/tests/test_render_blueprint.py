"""render.yaml (the Render Blueprint) stays free, safe and in step with the code (D-038)."""

from pathlib import Path

import yaml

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
