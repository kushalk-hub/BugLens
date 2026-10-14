"""Webhook intake: verify, dedupe and store provider deliveries."""

from __future__ import annotations

from collections.abc import Mapping

try:
    import psycopg
except ImportError:  # optional `db` extra not installed (demo/test envs)
    psycopg = None  # type: ignore[no-redef]

from backend.app.core.database import connection
from shared.api_contracts.models import WebhookAcceptedResponse
from shared.errors import BugLensError, ErrorCode

try:
    # Thin seam for testing (monkeypatched in backend/tests/test_webhook_api.py).
    # Guarded: the retrieval chain needs the optional Postgres driver.
    from retrieval.webhooks.handler import handle_webhook
except ImportError:
    handle_webhook = None  # type: ignore[no-redef]

_PROVIDERS = {"jira": "JIRA", "github": "GITHUB"}


def _db_errors() -> tuple[type[BaseException], ...]:
    """Driver error types for Postgres handlers (empty without the driver).

    ``connection()`` already raises ``BugLensError`` when the optional driver
    is absent; that must propagate, not be converted.
    """

    return (psycopg.Error,) if psycopg is not None else ()


def handle_provider_webhook(
    provider: str, headers: Mapping[str, str], body: bytes
) -> WebhookAcceptedResponse:
    normalized = _PROVIDERS.get((provider or "").strip().lower())
    if normalized is None:
        raise BugLensError(
            ErrorCode.NOT_FOUND, f"Unsupported webhook provider '{provider}'."
        )

    try:
        with connection() as conn:
            if handle_webhook is None:  # unreachable: connection() needs the driver
                raise BugLensError(
                    ErrorCode.INTERNAL_ERROR, "Webhook handler is unavailable."
                )
            result = handle_webhook(conn, provider=normalized, headers=headers, body=body)
            conn.commit()
    except _db_errors() as exc:
        raise BugLensError(
            ErrorCode.INTERNAL_ERROR, "Could not persist the webhook event."
        ) from exc

    if not result.signature_valid:
        raise BugLensError(ErrorCode.UNAUTHORIZED, "Webhook signature verification failed.")

    return WebhookAcceptedResponse(event_id=result.event_id, duplicate=result.duplicate)
