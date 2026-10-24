"""In-memory persistence layer (stands in for a SQL repository)."""

from __future__ import annotations

from demoapp.errors import OrderNotFound, UserNotFound
from demoapp.models import Order, User


class InMemoryRepository:
    def __init__(self) -> None:
        self._users: dict[str, User] = {}
        self._orders: dict[str, Order] = {}

    def save_user(self, user: User) -> User:
        self._users[user.id] = user
        return user

    def get_user(self, user_id: str) -> User:
        try:
            return self._users[user_id]
        except KeyError as exc:
            raise UserNotFound(user_id) from exc

    def save_order(self, order: Order) -> Order:
        self._orders[order.id] = order
        return order

    def get_order(self, order_id: str) -> Order:
        try:
            return self._orders[order_id]
        except KeyError as exc:
            raise OrderNotFound(order_id) from exc
