"""Tests for webhook signature verification and normalisation helpers."""

from __future__ import annotations

import hashlib
import hmac
import json

from retrieval.webhooks.handler import _event_id, _event_type
from retrieval.webhooks.verify import verify_signature


def _github_signature(secret: str, body: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def test_verify_github_valid_signature() -> None:
    body = b'{"action":"opened"}'
    signature = _github_signature("topsecret", body)
    assert verify_signature("GITHUB", "topsecret", body, signature)


def test_verify_rejects_wrong_secret_and_tampered_body() -> None:
    body = b"{}"
    valid = _github_signature("topsecret", body)
    assert not verify_signature("GITHUB", "topsecret", body, _github_signature("other", body))
    assert not verify_signature("GITHUB", "topsecret", body + b" ", valid)


def test_verify_fails_closed_without_secret_or_signature() -> None:
    assert not verify_signature("GITHUB", None, b"{}", "sha256=deadbeef")
    assert not verify_signature("GITHUB", "secret", b"{}", None)


def test_verify_jira_bare_hex_signature() -> None:
    body = b'{"webhookEvent":"jira:issue_created"}'
    signature = hmac.new(b"jsecret", body, hashlib.sha256).hexdigest()
    assert verify_signature("JIRA", "jsecret", body, signature)


def test_event_id_prefers_delivery_header() -> None:
    headers = {"x-github-delivery": "abc-123", "x-github-event": "issues"}
    payload = json.loads(b'{"id": 42}')
    assert _event_id("GITHUB", headers, payload, b"{}") == "abc-123"
    assert _event_type("GITHUB", headers, payload) == "issues"


def test_event_id_falls_back_to_body_hash() -> None:
    body = b'{"no":"id"}'
    payload = json.loads(body)
    expected = hashlib.sha256(body).hexdigest()
    assert _event_id("JIRA", {}, payload, body) == expected
