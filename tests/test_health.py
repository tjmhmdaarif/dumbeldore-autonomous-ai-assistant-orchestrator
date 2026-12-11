from fastapi.testclient import TestClient

from services.core.config import Settings
from services.core.main import create_app


def test_root_returns_service_metadata():
    app = create_app(Settings())
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "service": "dumbeldore-core",
        "version": "0.3.0",
        "environment": "development",
    }


def test_health_returns_ok_and_utc_time():
    app = create_app(Settings())
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["app"] == "dumbeldore-core"
    assert body["version"] == "0.3.0"
    assert body["environment"] == "development"
    assert body["time"].endswith("+00:00") or body["time"].endswith("Z")


def test_docs_endpoints_can_be_disabled():
    app = create_app(Settings(docs_enabled=False))
    with TestClient(app) as client:
        assert client.get("/docs").status_code == 404
        assert client.get("/redoc").status_code == 404
        assert client.get("/health").status_code == 200
