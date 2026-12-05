from fastapi.testclient import TestClient

from app.api.health import get_db_status
from app.config import Settings
from app.db.session import DatabaseStatus
from app.main import create_app


def client_with_db(status: DatabaseStatus) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_db_status] = lambda: status
    return TestClient(app)


def test_health_ok_when_database_ok():
    res = client_with_db(DatabaseStatus("ok", "PostgreSQL 17")).get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["app"] == "OriginIQ"
    assert body["database"] == {"status": "ok", "detail": "PostgreSQL 17"}


def test_health_degraded_when_database_down():
    res = client_with_db(DatabaseStatus("unavailable", "OperationalError")).get("/api/v1/health")
    assert res.status_code == 200
    assert res.json()["status"] == "degraded"


def test_unknown_route_uses_standard_error_shape():
    res = client_with_db(DatabaseStatus("ok")).get("/api/v1/does-not-exist")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "http_404"


def test_health_hides_details_outside_development(monkeypatch):
    import app.api.health as health_module

    monkeypatch.setattr(health_module, "get_settings", lambda: Settings(app_env="production"))
    body = client_with_db(DatabaseStatus("ok", "PostgreSQL 17")).get("/api/v1/health").json()
    assert body["status"] == "ok"
    assert body["version"] is None
    assert body["environment"] is None
    assert body["database"] == {"status": "ok", "detail": None}
