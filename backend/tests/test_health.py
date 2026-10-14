from fastapi.testclient import TestClient

from backend.app.main import app
from shared.api_contracts.models import HealthResponse


def test_health_endpoint_returns_expected_response(monkeypatch):
    monkeypatch.setattr("backend.app.api.v1.health.is_reachable", lambda: True)

    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200

    payload = response.json()
    health = HealthResponse.model_validate(payload)

    assert set(payload) == {"status", "version", "components", "time"}
    assert health.status == "ok"
    assert health.version == "0.1.0"
    assert health.components == {"database": "ok", "llm": "unconfigured"}
    assert health.time.tzinfo is not None


def test_health_reports_503_when_database_is_down(monkeypatch):
    monkeypatch.setattr("backend.app.api.v1.health.is_reachable", lambda: False)

    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 503
    assert response.json()["status"] == "down"
    assert response.json()["components"]["database"] == "down"
