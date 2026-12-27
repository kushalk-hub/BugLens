import pytest

from backend.app.core.config import Settings
from backend.app.main import app
from backend.app.api.v1 import investigations
from fastapi.testclient import TestClient


def test_production_settings_reject_disabled_authentication():
    with pytest.raises(ValueError, match="AUTH_ENABLED must be true"):
        Settings(app_env="production", auth_enabled=False)


def test_production_settings_accept_explicit_origins_and_authentication():
    settings = Settings(
        app_env="production",
        auth_enabled=True,
        cors_allow_origins="https://buglens.example",
    )
    assert settings.cors_origins() == ["https://buglens.example"]
    assert settings.secure_auth_cookie() is True


def test_production_settings_reject_wildcard_cors():
    with pytest.raises(ValueError, match="CORS origins must be explicit"):
        Settings(app_env="production", auth_enabled=True, cors_allow_origins="*")


def test_prometheus_metrics_endpoint_exports_http_metrics():
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        response = client.get("/metrics")
    assert response.status_code == 200
    assert "buglens_http_requests_total" in response.text
    assert "buglens_graphify_generation_seconds_count" in response.text


def test_investigation_concurrency_is_bounded():
    slots = investigations._INVESTIGATION_SLOTS
    assert slots.acquire(blocking=False)
    assert slots.acquire(blocking=False)
    assert not slots.acquire(blocking=False)
    slots.release()
    slots.release()
