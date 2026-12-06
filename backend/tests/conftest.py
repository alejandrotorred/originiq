"""Shared fixtures for database tests.

How isolation works: each test opens one connection and starts a transaction. The
app's sessions run inside it using SAVEPOINTs, so their commit() calls succeed, but
everything is rolled back when the test ends. The real database stays unchanged.
"""

import os

# Tests start from known settings, whatever the developer's .env says. Tests that
# need sign-in, rate limits or the PDF child process switch them on themselves.
os.environ["ACCESS_CODE"] = ""
os.environ["RATE_LIMITS_ENABLED"] = "false"
os.environ["PDF_ISOLATION"] = "inline"

import uuid  # noqa: E402
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from alembic import command
from app.db.models import Workspace
from app.db.session import check_database, get_engine, get_session
from app.main import create_app

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
DB_OK = check_database().status == "ok"

requires_db = pytest.mark.skipif(not DB_OK, reason="PostgreSQL not reachable")


@pytest.fixture(scope="session")
def migrated() -> None:
    """Bring the schema to the latest migration once per test run."""
    command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")


@pytest.fixture
def db_session(migrated) -> Iterator[Session]:
    engine = get_engine()
    assert engine is not None
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def workspace(db_session: Session) -> Workspace:
    ws = Workspace(name=f"test-{uuid.uuid4()}", is_demo=True)
    db_session.add(ws)
    db_session.commit()
    return ws


@pytest.fixture
def client(db_session: Session) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_session] = lambda: db_session
    return TestClient(app)


@pytest.fixture
def demo_files() -> dict[str, bytes]:
    demo = REPO_ROOT / "data" / "demo"
    return {
        "suppliers.csv": (demo / "suppliers.csv").read_bytes(),
        "products.xlsx": (demo / "products.xlsx").read_bytes(),
    }


@pytest.fixture
def upload_dir(tmp_path, monkeypatch) -> Path:
    """Send uploaded PDFs to a temporary folder instead of data/uploads/."""
    from app.config import get_settings

    folder = tmp_path / "uploads"
    monkeypatch.setattr(get_settings(), "upload_dir", folder)
    return folder


@pytest.fixture
def golden_pdf() -> Callable[[str], bytes]:
    folder = REPO_ROOT / "data" / "demo" / "documents"
    return lambda name: (folder / name).read_bytes()
