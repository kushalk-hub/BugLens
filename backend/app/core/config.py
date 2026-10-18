"""Application settings, sourced from the environment (see ``.env.example``)."""

from __future__ import annotations

from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Backend configuration. Every value is overridable via environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"

    database_url: str = (
        "sqlite+aiosqlite:///./buglens_demo.db"
    )
    investigation_repository: str = "memory"

    cors_allow_origins: str = "http://localhost:5173"

    llm_provider: str = "heuristic"
    openrouter_api_key: str = ""
    openrouter_model: str = "openai/gpt-4o-mini"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"
    # ``.env.example`` documents LLM_REQUEST_TIMEOUT_SECONDS / LLM_MAX_RETRIES.
    # Accept those names (and the field names) so a documented setting is never
    # silently ignored. One LLM attempt may take up to ``llm_timeout_seconds``.
    llm_timeout_seconds: float = Field(
        60.0,
        validation_alias=AliasChoices(
            "LLM_REQUEST_TIMEOUT_SECONDS", "LLM_TIMEOUT_SECONDS", "llm_timeout_seconds"
        ),
    )
    llm_max_retries: int = Field(
        1, validation_alias=AliasChoices("LLM_MAX_RETRIES", "llm_max_retries")
    )

    def sqlalchemy_dsn(self) -> str:
        """Return a plain libpq DSN suitable for psycopg."""

        dsn = self.database_url
        for prefix in ("postgresql+psycopg://", "postgresql+psycopg2://"):
            if dsn.startswith(prefix):
                return "postgresql://" + dsn[len(prefix) :]
        return dsn

    def cors_origins(self) -> list[str]:
        return [item.strip() for item in self.cors_allow_origins.split(",") if item.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
