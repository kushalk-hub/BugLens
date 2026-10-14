"""Normalise and persist incoming webhook events.

The handler verifies the signature, extracts a stable event id and type, and
stores the raw payload idempotently. Redelivered events are detected via the
``(provider, external_event_id)`` unique constraint so downstream processing is
not repeated.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass

import psycopg

from retrieval.config import get_settings
from retrieval.db import insert_webhook_event
from retrieval.webhooks.verify import verify_signature


@dataclass(slots=True)
class WebhookResult:
    """Outcome of handling one webhook delivery."""

    event_id: str
    accepted: bool
    duplicate: bool
    signature_valid: bool
    event_type: str | None = None


def _headers_lower(headers: Mapping[str, str]) -> dict[str, str]:
    return {key.lower(): value for key, value in headers.items()}


def _secret_for(provider: str) -> str | None:
    settings = get_settings()
    if provider == "JIRA":
        return settings.jira_webhook_secret
    if provider == "GITHUB":
        return settings.github_webhook_secret
    return None


def _signature_header(provider: str, headers: dict[str, str]) -> str | None:
    if provider == "GITHUB":
        return headers.get("x-hub-signature-256") or headers.get("x-hub-signature")
    return headers.get("x-hub-signature") or headers.get("x-atlassian-webhook-signature")


def _event_id(provider: str, headers: dict[str, str], payload: dict, body: bytes) -> str:
    if provider == "GITHUB":
        if value := headers.get("x-github-delivery"):
            return value
    else:
        if value := headers.get("x-atlassian-webhook-identifier"):
            return value
    if isinstance(payload, dict) and "id" in payload:
        return str(payload["id"])
    return hashlib.sha256(body).hexdigest()


def _event_type(provider: str, headers: dict[str, str], payload: dict) -> str | None:
    if provider == "GITHUB":
        return headers.get("x-github-event")
    if isinstance(payload, dict):
        return (
            payload.get("webhookEvent")
            or payload.get("eventType")
            or payload.get("issue_event_type_name")
        )
    return None


def handle_webhook(
    conn: psycopg.Connection,
    *,
    provider: str,
    headers: Mapping[str, str],
    body: bytes,
) -> WebhookResult:
    """Verify, dedupe and store a webhook delivery.

    Invalid signatures are still recorded (``signature_valid = false``) so they
    are auditable, but the caller must not act on their payload.
    """

    provider = provider.upper()
    lowered = _headers_lower(headers)
    signature = _signature_header(provider, lowered)
    signature_valid = verify_signature(provider, _secret_for(provider), body, signature)

    try:
        payload = json.loads(body) if body else {}
    except json.JSONDecodeError:
        payload = {}
    if not isinstance(payload, dict):
        payload = {"data": payload}

    event_id = _event_id(provider, lowered, payload, body)
    event_type = _event_type(provider, lowered, payload)
    accepted, duplicate = insert_webhook_event(
        conn,
        provider=provider,
        external_event_id=event_id,
        event_type=event_type,
        payload=payload,
        signature_valid=signature_valid,
    )
    return WebhookResult(
        event_id=event_id,
        accepted=accepted,
        duplicate=duplicate,
        signature_valid=signature_valid,
        event_type=event_type,
    )
