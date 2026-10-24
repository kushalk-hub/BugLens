"""User cache. DEMO-003 lives here (stale cache after update)."""

from __future__ import annotations

from demoapp.models import User
from demoapp.repository import InMemoryRepository


class UserCache:
    def __init__(self, repository: InMemoryRepository) -> None:
        self._repository = repository
        self._data: dict[str, User] = {}

    def get(self, user_id: str) -> User:
        key = f"user:{user_id}"
        if key not in self._data:
            self._data[key] = self._repository.get_user(user_id)
        return self._data[key]

    def update(self, user: User) -> User:
        """Persist and refresh the cache entry.

        DEMO-003: the baseline writes a versioned key that ``get`` never reads,
        so callers keep seeing the stale user.
        """
        self._repository.save_user(user)
        self._data[f"user:{user.id}"] = user
        return user

    def invalidate(self, user_id: str) -> None:
        self._data.pop(f"user:{user_id}", None)
