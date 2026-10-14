"""Webhook intake: verify, dedupe and store provider deliveries."""

from __future__ import annotations

from collections.abc import Mapping

import psycopg

from backend.app.core.database import connection
from retrieval.webhooks.handler import handle_webhook
from shared.api_contracts.models import WebhookAcceptedResponse
from shared.errors import BugLensError, ErrorCode

_PROVIDERS = {"jira": "JIRA", "github": "GITHUB"}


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
            result = handle_webhook(conn, provider=normalized, headers=headers, body=body)
            conn.commit()
    except psycopg.Error as exc:
        raise BugLensError(
            ErrorCode.INTERNAL_ERROR, "Could not persist the webhook event."
        ) from exc

    if not result.signature_valid:
        raise BugLensError(ErrorCode.UNAUTHORIZED, "Webhook signature verification failed.")

    return WebhookAcceptedResponse(event_id=result.event_id, duplicate=result.duplicate)
