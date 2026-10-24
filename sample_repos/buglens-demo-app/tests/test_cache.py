from demoapp.cache import UserCache
from demoapp.models import User
from demoapp.repository import InMemoryRepository


def _cache_with_user() -> UserCache:
    repository = InMemoryRepository()
    repository.save_user(User(id="u1", name="Old Name", role="customer"))
    return UserCache(repository)


def test_cache_returns_updated_user():
    """DEMO-003 regression: update must not leave a stale cached value."""
    cache = _cache_with_user()
    assert cache.get("u1").name == "Old Name"
    cache.update(User(id="u1", name="New Name", role="customer"))
    assert cache.get("u1").name == "New Name"


def test_invalidate_forces_reload():
    cache = _cache_with_user()
    cache.get("u1")
    cache.invalidate("u1")
    assert cache.get("u1").name == "Old Name"
