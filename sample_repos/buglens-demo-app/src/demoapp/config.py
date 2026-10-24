"""Application configuration."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    currency: str = "USD"
    cache_ttl_seconds: int = 60
    max_discount: float = 0.5


DEFAULT_SETTINGS = Settings()
