"""Runs only when a real PostgreSQL is reachable (local dev or CI with a DB service)."""

import pytest

from app.db.session import check_database

db_status = check_database()


@pytest.mark.skipif(db_status.status != "ok", reason=f"database {db_status.status}")
def test_real_database_reports_postgres_version():
    assert db_status.detail is not None
    assert db_status.detail.startswith("PostgreSQL ")
