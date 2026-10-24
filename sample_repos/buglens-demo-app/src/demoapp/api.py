"""Thin API layer that composes the demo services."""

from __future__ import annotations

from demoapp.auth import require_admin
from demoapp.cache import UserCache
from demoapp.models import User
from demoapp.repository import InMemoryRepository
from demoapp.services import calculate_order_total


def checkout(
    repository: InMemoryRepository,
    users: UserCache,
    user_id: str,
    order_id: str,
) -> dict[str, object]:
    user = users.get(user_id)
    order = repository.get_order(order_id)
    total = calculate_order_total(order, user)
    return {"order_id": order.id, "total": total, "currency": "USD"}


def perform_admin_action(user: User, action: str) -> dict[str, object]:
    require_admin(user)
    return {"action": action, "status": "accepted"}
