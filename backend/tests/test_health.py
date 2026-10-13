from fastapi.testclient import TestClient

from backend.app.main import app
from shared.api_contracts.models import HealthResponse


def test_health_endpoint_returns_expected_response():
    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200

    payload = response.json()
    health = HealthResponse.model_validate(payload)

    assert set(payload) == {"status", "version", "components", "time"}
    assert health.status == "ok"
    assert health.version == "0.1.0"
    assert health.components == {"api": "ok"}
    assert health.time.tzinfo is not None
