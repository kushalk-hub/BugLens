"""Jira REST client and payload normalisation.

Read-only: searches issues and maps them to :class:`retrieval.models.Document`.
Credentials come from ``JIRA_*`` settings; when they are absent the client is
disabled and callers fall back to seeded data.
"""

from __future__ import annotations

from typing import Any

import httpx

from retrieval.config import get_settings
from retrieval.indexing.loader import normalize
from retrieval.models import Document


def jira_configured() -> bool:
    settings = get_settings()
    return bool(settings.jira_base_url and settings.jira_email and settings.jira_api_token)


def _issue_to_document(issue: dict[str, Any], base_url: str) -> Document:
    fields = issue.get("fields", {})
    key = issue.get("key", "")
    summary = fields.get("summary", "") or key
    description = fields.get("description") or ""
    if isinstance(description, dict):
        description = _adf_to_text(description)
    return normalize(
        source_type="JIRA",
        external_id=key,
        title=f"{key} {summary}".strip(),
        body=str(description),
        source_url=f"{base_url.rstrip('/')}/browse/{key}",
        affected_files=[],
        synthetic=False,
    )


def _adf_to_text(node: Any) -> str:
    """Flatten Atlassian Document Format content to plain text."""

    if isinstance(node, str):
        return node
    if isinstance(node, list):
        return " ".join(_adf_to_text(item) for item in node)
    if isinstance(node, dict):
        parts = [_adf_to_text(node.get("text", ""))]
        parts.extend(_adf_to_text(node.get("content", [])))
        return " ".join(part for part in parts if part)
    return ""


def fetch_issues(jql: str, *, limit: int = 25) -> list[Document]:
    """Search Jira with ``jql`` and return normalised documents.

    Raises ``RuntimeError`` when Jira is not configured.
    """

    settings = get_settings()
    if not jira_configured():
        raise RuntimeError("Jira integration is not configured")
    url = f"{settings.jira_base_url.rstrip('/')}/rest/api/3/search"
    response = httpx.get(
        url,
        params={"jql": jql, "maxResults": limit, "fields": "summary,description"},
        auth=(settings.jira_email or "", settings.jira_api_token or ""),
        timeout=30.0,
    )
    response.raise_for_status()
    base_url = settings.jira_base_url or ""
    return [_issue_to_document(issue, base_url) for issue in response.json().get("issues", [])]
