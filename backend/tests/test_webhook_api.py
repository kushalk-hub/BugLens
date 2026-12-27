from contextlib import contextmanager

import pytest

psycopg = pytest.importorskip(
    "psycopg", reason="webhook persistence tests need the optional Postgres driver"
)

from fastapi.testclient import TestClient  # noqa: E402

from backend.app.main import app  # noqa: E402
from retrieval.webhooks.handler import WebhookResult  # noqa: E402


class _FakeConnection:
    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        pass


@contextmanager
def _fake_connection():
    yield _FakeConnection()


def _patch_handler(monkeypatch, result: WebhookResult) -> None:
    monkeypatch.setattr("backend.app.services.webhook_service.connection", _fake_connection)
    monkeypatch.setattr(
        "backend.app.services.webhook_service.handle_webhook",
        lambda *_args, **_kwargs: result,
    )


def test_unsupported_provider_returns_not_found():
    with TestClient(app) as client:
        response = client.post("/api/v1/webhooks/gitlab", json={"id": "1"})

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_invalid_signature_returns_unauthorized(monkeypatch):
    _patch_handler(
        monkeypatch,
        WebhookResult(
            event_id="evt-1", accepted=True, duplicate=False, signature_valid=False
        ),
    )

    with TestClient(app) as client:
        response = client.post("/api/v1/webhooks/github", json={"id": "evt-1"})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_accepted_webhook_returns_202(monkeypatch):
    _patch_handler(
        monkeypatch,
        WebhookResult(
            event_id="evt-1", accepted=True, duplicate=False, signature_valid=True
        ),
    )

    with TestClient(app) as client:
        response = client.post("/api/v1/webhooks/jira", json={"id": "evt-1"})

    assert response.status_code == 202
    assert response.json() == {"status": "accepted", "event_id": "evt-1", "duplicate": False}


def test_duplicate_webhook_is_flagged(monkeypatch):
    _patch_handler(
        monkeypatch,
        WebhookResult(
            event_id="evt-1", accepted=False, duplicate=True, signature_valid=True
        ),
    )

    with TestClient(app) as client:
        response = client.post("/api/v1/webhooks/jira", json={"id": "evt-1"})

    assert response.status_code == 202
    assert response.json()["duplicate"] is True


def test_oversized_webhook_is_rejected_before_handler(monkeypatch):
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/webhooks/github",
            content=b"{}",
            headers={"content-length": str(1_048_577)},
        )
    assert response.status_code == 413
