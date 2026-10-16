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

    # Embedding pipeline (batching / retries / failure reporting).
    embedding_batch_size: int = 32
    embedding_max_retries: int = 3
    embedding_retry_backoff_seconds: float = 0.5
    embedding_timeout_seconds: float = 60.0

    # Hybrid search.
    retrieval_top_k: int = 10
    rrf_k: int = 60
    retrieval_min_score: float = 0.01
    # Candidates pulled from each retriever before fusion (per retriever).
    retrieval_candidate_limit: int = 50
    # Weighted RRF: each retriever's contribution to the fused score.
    retrieval_weight_vector: float = 1.0
    retrieval_weight_keyword: float = 1.0
    retrieval_weight_fuzzy: float = 1.0
    # Chunking (section-level retrieval).
    retrieval_chunk_size: int = 800
    retrieval_store_chunks: bool = True

    # Optional reranker (disabled by default).
    reranker_enabled: bool = False
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    # Never rerank more than this many fused candidates (cross-encoder is slow).
    reranker_max_candidates: int = 20
    # When the cross-encoder is unavailable, use a clearly-labelled lexical
    # fallback instead of silently skipping the rerank stage.
    reranker_fallback_enabled: bool = True

    # Confluence (live REST). When absent, Confluence content is index-only.
    confluence_spaces: str = ""
    confluence_page_limit: int = 25
    confluence_request_timeout: float = 30.0
    confluence_max_retries: int = 3
    confluence_verify_ssl: bool = True
    confluence_sync_enabled: bool = False
    confluence_cql: str = ""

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
