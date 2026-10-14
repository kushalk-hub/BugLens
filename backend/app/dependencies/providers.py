"""FastAPI dependency providers."""

from __future__ import annotations

from functools import lru_cache

from backend.app.core.config import Settings, get_settings
from backend.app.repositories.investigation_repository import (
    InMemoryInvestigationRepository,
    InvestigationRepository,
    PostgresInvestigationRepository,
)


def get_settings_dependency() -> Settings:
    return get_settings()


@lru_cache(maxsize=1)
def get_repository_dependency() -> InvestigationRepository:
    settings = get_settings()
    if settings.investigation_repository.strip().lower() == "memory":
        return InMemoryInvestigationRepository()
    return PostgresInvestigationRepository()
