"""Database engine and a small connectivity check."""

from collections.abc import Iterator
from dataclasses import dataclass
from functools import lru_cache

from fastapi import HTTPException
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings


@lru_cache
def get_engine() -> Engine | None:
    url = get_settings().database_url
    if not url:
        return None
    return create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 3})


@lru_cache
def get_sessionmaker() -> sessionmaker[Session] | None:
    engine = get_engine()
    if engine is None:
        return None
    return sessionmaker(bind=engine, expire_on_commit=False)


def get_session() -> Iterator[Session]:
    """FastAPI dependency: one database session per request, always closed."""
    factory = get_sessionmaker()
    if factory is None:
        raise HTTPException(status_code=503, detail="Database is not configured")
    with factory() as session:
        yield session


@dataclass(frozen=True)
class DatabaseStatus:
    status: str  # "ok" | "unavailable" | "not_configured"
    detail: str | None = None


def check_database() -> DatabaseStatus:
    engine = get_engine()
    if engine is None:
        return DatabaseStatus("not_configured", "DATABASE_URL is not set")
    try:
        with engine.connect() as conn:
            version = conn.execute(text("SHOW server_version")).scalar_one()
        return DatabaseStatus("ok", f"PostgreSQL {version}")
    except Exception as exc:  # report the type only; messages can contain connection details
        return DatabaseStatus("unavailable", type(exc).__name__)
