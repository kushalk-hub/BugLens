"""Checkout services. DEMO-001 lives here (null discount handling)."""

from __future__ import annotations

from demoapp.errors import ValidationError
from demoapp.models import Order, User


def calculate_order_total(order: Order, user: User) -> float:
    """Return the order total after the user's discount.

    DEMO-001: users without a discount have ``discount=None``; the buggy
    baseline applies ``1 - None`` and raises ``TypeError``.
    """
    if not order.items:
        raise ValidationError("An order must contain at least one item")
    subtotal = sum(item.unit_price * item.quantity for item in order.items)
    discount = user.discount or 0.0
    return round(subtotal * (1 - discount), 2)
