from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.config import APP_DISPLAY_NAME, APP_VERSION, get_settings
from app.db.session import DatabaseStatus, check_database

router = APIRouter(tags=["health"])


class DatabaseHealth(BaseModel):
    status: str
    detail: str | None = None


class HealthResponse(BaseModel):
    status: str  # "ok" when everything works, "degraded" when the database does not
    app: str
    version: str | None = None
    environment: str | None = None
    database: DatabaseHealth


def get_db_status() -> DatabaseStatus:
    return check_database()


@router.get("/health", response_model=HealthResponse)
def health(db: Annotated[DatabaseStatus, Depends(get_db_status)]) -> HealthResponse:
    settings = get_settings()
    # Outside development, hide details (versions, environment) that help an attacker.
    show_details = settings.app_env == "development"
    return HealthResponse(
        status="ok" if db.status == "ok" else "degraded",
        app=APP_DISPLAY_NAME,
        version=APP_VERSION if show_details else None,
        environment=settings.app_env if show_details else None,
        database=DatabaseHealth(status=db.status, detail=db.detail if show_details else None),
    )
