"""Webhook signature verification (HMAC-SHA256).

Webhook payloads are treated as untrusted: the signature is verified before any
processing, and the verification result is stored with the event. GitHub uses
``X-Hub-Signature-256: sha256=<hex>``; Jira sends a bare hex HMAC-SHA256 in
``X-Hub-Signature``.
"""

from __future__ import annotations

import hashlib
import hmac


def _hmac_sha256_hex(secret: str, body: bytes) -> str:
    return hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def verify_signature(
    provider: str, secret: str | None, body: bytes, signature: str | None
) -> bool:
    """Return whether ``signature`` is a valid HMAC for ``body``.

    Missing secret or signature always fails closed (returns ``False``).
    """

    if not secret or not signature:
        return False
    provider = provider.upper()
    candidate = signature.strip()
    if provider == "GITHUB":
        expected = f"sha256={_hmac_sha256_hex(secret, body)}"
        return hmac.compare_digest(expected, candidate)
    expected = _hmac_sha256_hex(secret, body)
    if candidate.startswith("sha256="):
        candidate = candidate[len("sha256=") :]
    return hmac.compare_digest(expected, candidate)
