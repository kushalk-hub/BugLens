"""Retrieval configuration (environment-driven).

Kept independent of the backend's settings so ``retrieval`` can be imported
and tested on its own. Values come from the process environment and an
optional ``.env`` file at the repository root.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_DATABASE_URL = "postgresql://buglens:buglens_dev_password@localhost:5432/buglens"


class RetrievalSettings(BaseSettings):
    """Settings for retrieval, embeddings, reranking and integrations.

    Field names map case-insensitively to environment variables, e.g.
    ``database_url`` <- ``DATABASE_URL``.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database (PostgreSQL 16 + pgvector per ADR-0007).
    database_url: str = DEFAULT_DATABASE_URL

    # Embeddings: sentence-transformers all-MiniLM-L6-v2 (dim 384).
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dim: int = 384
    retrieval_embeddings_enabled: bool = True

    # Hybrid search.
    retrieval_top_k: int = 10
    rrf_k: int = 60
    retrieval_min_score: float = 0.01

    # Optional reranker (disabled by default).
    reranker_enabled: bool = False
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    # Integrations (all optional; retrieval works from seeds alone).
    jira_base_url: str | None = None
    jira_email: str | None = None
    jira_api_token: str | None = None
    jira_webhook_secret: str | None = None

    confluence_base_url: str | None = None
    confluence_email: str | None = None
    confluence_api_token: str | None = None

    github_token: str | None = None
    github_webhook_secret: str | None = None
    github_default_repo: str | None = None


@lru_cache(maxsize=1)
def get_settings() -> RetrievalSettings:
    """Return the cached retrieval settings."""

    return RetrievalSettings()
