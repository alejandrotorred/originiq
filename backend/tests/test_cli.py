"""The `prestart` command run before each production start (scripts/start.sh)."""

from pathlib import Path

import pytest

from alembic import command
from app import cli
from app.config import Settings

GOOD_CODE = "Xk3pQ9vT2mLr7wZa"
GOOD_SECRET = "s" * 40


def settings(**overrides) -> Settings:
    values = {
        "app_env": "production",
        "database_url": "postgresql+psycopg://user:pw@db.example/originiq",
        "access_code": GOOD_CODE,
        "session_secret": GOOD_SECRET,
        "cors_origins": "https://demo.example",
        "rate_limits_enabled": True,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


@pytest.fixture
def calls(monkeypatch) -> list:
    """Record migrations and demo loading instead of touching a database."""
    recorded: list = []
    monkeypatch.setattr(
        command, "upgrade", lambda config, rev: recorded.append(("upgrade", config, rev))
    )
    monkeypatch.setattr(cli, "main", lambda argv: recorded.append(("main", argv)) or 0)
    return recorded


def test_prestart_refuses_unsafe_production_settings_before_touching_the_db(
    monkeypatch, calls, capsys
):
    monkeypatch.setattr(cli, "get_settings", lambda: settings(access_code="short"))
    assert cli.prestart() == 1
    assert calls == []
    assert "ACCESS_CODE" in capsys.readouterr().out


def test_prestart_needs_a_database_url(monkeypatch, calls):
    monkeypatch.setattr(cli, "get_settings", lambda: settings(database_url=None))
    assert cli.prestart() == 1
    assert calls == []


def test_prestart_migrates_then_loads_the_demo(monkeypatch, calls):
    monkeypatch.setattr(cli, "get_settings", lambda: settings())
    assert cli.prestart() == 0
    (kind, config, rev), second = calls
    assert (kind, rev) == ("upgrade", "head")
    assert Path(config.config_file_name) == cli.BACKEND_DIR / "alembic.ini"
    assert second == ("main", ["load-demo"])


def test_unknown_command_prints_usage(capsys):
    assert cli.main(["nope"]) == 2
    assert "prestart" in capsys.readouterr().out
