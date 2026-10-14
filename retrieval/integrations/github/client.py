"""GitHub REST client for issues, pull requests and commits.

Maps API objects to :class:`retrieval.models.Document`. Uses ``GITHUB_TOKEN``
when present (higher rate limits); public repos work without it.
"""

from __future__ import annotations

from typing import Any

import httpx

from retrieval.config import get_settings
from retrieval.indexing.loader import normalize
from retrieval.models import Document

_API = "https://api.github.com"


def _headers() -> dict[str, str]:
    settings = get_settings()
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"
    return headers


def _issue_to_document(repo: str, issue: dict[str, Any]) -> Document:
    number = issue.get("number")
    title = issue.get("title", "")
    body = issue.get("body") or ""
    is_pr = "pull_request" in issue
    source_type = "GITHUB_PR" if is_pr else "GITHUB_ISSUE"
    kind = "pull" if is_pr else "issues"
    return normalize(
        source_type=source_type,
        external_id=f"{repo}#{number}",
        title=f"{repo}#{number} {title}".strip(),
        body=str(body),
        source_url=issue.get("html_url") or f"https://github.com/{repo}/{kind}/{number}",
        affected_files=[],
        synthetic=False,
    )


def fetch_issues(repo: str, *, state: str = "all", limit: int = 25) -> list[Document]:
    """Fetch issues and pull requests for ``repo`` (``owner/name``)."""

    response = httpx.get(
        f"{_API}/repos/{repo}/issues",
        params={"state": state, "per_page": limit},
        headers=_headers(),
        timeout=30.0,
    )
    response.raise_for_status()
    return [_issue_to_document(repo, issue) for issue in response.json()]


def fetch_commits(repo: str, *, limit: int = 25) -> list[Document]:
    """Fetch recent commits for ``repo`` and normalise them as documents."""

    response = httpx.get(
        f"{_API}/repos/{repo}/commits",
        params={"per_page": limit},
        headers=_headers(),
        timeout=30.0,
    )
    response.raise_for_status()
    documents: list[Document] = []
    for commit in response.json():
        sha = commit.get("sha", "")
        message = (commit.get("commit", {}) or {}).get("message", "")
        title = message.splitlines()[0] if message else sha[:7]
        documents.append(
            normalize(
                source_type="GITHUB_PR",
                external_id=f"{repo}@{sha}",
                title=f"{repo} {sha[:7]} {title}".strip(),
                body=message,
                source_url=commit.get("html_url"),
                affected_files=[],
                synthetic=False,
            )
        )
    return documents
