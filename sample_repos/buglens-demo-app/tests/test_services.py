from demoapp.models import Order, OrderItem, User
from demoapp.services import calculate_order_total


def test_total_without_discount_treats_discount_as_zero():
    """DEMO-001 regression: users without a discount must still check out."""
    user = User(id="u1", name="Ada", discount=None)
    order = Order(id="o1", user_id="u1", items=[OrderItem("sku-1", 25.0, 2)])
    assert calculate_order_total(order, user) == 50.0


def test_total_applies_discount():
    user = User(id="u1", name="Ada", discount=0.2)
    order = Order(id="o1", user_id="u1", items=[OrderItem("sku-1", 50.0, 2)])
    assert calculate_order_total(order, user) == 80.0
