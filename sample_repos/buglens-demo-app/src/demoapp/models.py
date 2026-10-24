"""Small domain model for the checkout demo."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class User:
    id: str
    name: str
    role: str = "customer"
    discount: float | None = None


@dataclass
class OrderItem:
    sku: str
    unit_price: float
    quantity: int


@dataclass
class Order:
    id: str
    user_id: str
    items: list[OrderItem] = field(default_factory=list)
    status: str = "OPEN"
