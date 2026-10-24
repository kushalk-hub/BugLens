from demoapp.api import checkout
from demoapp.cache import UserCache
from demoapp.models import Order, OrderItem, User
from demoapp.repository import InMemoryRepository


def test_checkout_endpoint_with_no_discount():
    """End-to-end composition of repository + cache + pricing (DEMO-001)."""
    repository = InMemoryRepository()
    repository.save_user(User(id="u1", name="Ada", discount=None))
    repository.save_order(
        Order(id="o1", user_id="u1", items=[OrderItem("sku-1", 30.0, 1)])
    )
    cache = UserCache(repository)
    result = checkout(repository, cache, "u1", "o1")
    assert result == {"order_id": "o1", "total": 30.0, "currency": "USD"}
