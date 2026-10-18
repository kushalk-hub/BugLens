"""Standalone configuration for the AI layer.

The backend has its own ``Settings`` object and passes it in explicitly, but
``ai/`` must also work on its own (tests, scripts, notebooks). This module reads
the same environment variables so both paths agree.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import AliasChoices, ConfigDict, Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    llm_provider: str = "heuristic"
    openrouter_api_key: str = ""
    openrouter_model: str = "openai/gpt-4o-mini"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"
    # Must match ``backend/app/core/config.py``: the same environment variables
    # drive both paths, including the names documented in ``.env.example``.
    llm_timeout_seconds: float = Field(
        60.0,
        validation_alias=AliasChoices(
            "LLM_REQUEST_TIMEOUT_SECONDS", "LLM_TIMEOUT_SECONDS", "llm_timeout_seconds"
        ),
    )
    llm_max_retries: int = Field(
        1, validation_alias=AliasChoices("LLM_MAX_RETRIES", "llm_max_retries")
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
