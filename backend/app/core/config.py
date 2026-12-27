"""Application settings, sourced from the environment (see ``.env.example``)."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from dotenv import load_dotenv
from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Populate os.environ for services that read configuration via os.getenv
# directly (e.g. SAMPLE_REPO_PATH), without overriding real env vars.
load_dotenv(dotenv_path=".env", override=False)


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

    cors_allow_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:5175,http://127.0.0.1:5175"
    )
    auth_cookie_name: str = "buglens_session"
    auth_enabled: bool = False
    auth_session_ttl_seconds: int = 28800
    auth_cookie_secure: bool = False
    auth_cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    llm_provider: str = "local"
    gpt2_model_path: str = ""
    gpt2_device: str = "cpu"
    gpt2_max_new_tokens: int = 160
    gpt2_temperature: float = 0.7
    gpt2_top_p: float = 0.95
    gpt2_repetition_penalty: float = 1.1
    llm_model: str = "gpt2"
    # ``.env.example`` documents LLM_REQUEST_TIMEOUT_SECONDS / LLM_MAX_RETRIES.
    # Accept those names (and the field names) so a documented setting is never
    # silently ignored. One LLM attempt may take up to ``llm_timeout_seconds``.
    llm_timeout_seconds: float = Field(
        90.0,
        validation_alias=AliasChoices(
            "LLM_REQUEST_TIMEOUT_SECONDS", "LLM_TIMEOUT_SECONDS", "llm_timeout_seconds"
        ),
    )
    llm_max_retries: int = Field(
        1, validation_alias=AliasChoices("LLM_MAX_RETRIES", "llm_max_retries")
    )

    # Observability (optional). When unset, observability endpoints return an explicit
    # simulated/demo mode so the UI never fabricates production telemetry.
    prometheus_url: str = ""
    loki_url: str = ""
    observability_simulation_allowed: bool = True

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        if self.app_env.strip().lower() == "production":
            if not self.auth_enabled:
                raise ValueError("AUTH_ENABLED must be true in production.")
            if not self.cors_origins() or "*" in self.cors_origins():
                raise ValueError("Production CORS origins must be explicit.")
            if self.auth_cookie_samesite == "none" and not self.secure_auth_cookie():
                raise ValueError("SameSite=None cookies require Secure.")
        return self

    def sqlalchemy_dsn(self) -> str:
        """Return a plain libpq DSN suitable for psycopg."""

        dsn = self.database_url
        for prefix in ("postgresql+psycopg://", "postgresql+psycopg2://"):
            if dsn.startswith(prefix):
                return "postgresql://" + dsn[len(prefix) :]
        return dsn

    def cors_origins(self) -> list[str]:
        return [item.strip() for item in self.cors_allow_origins.split(",") if item.strip()]

    def secure_auth_cookie(self) -> bool:
        return self.auth_cookie_secure or self.app_env.strip().lower() == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
