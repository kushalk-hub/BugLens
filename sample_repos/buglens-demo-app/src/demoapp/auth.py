"""Authorization helpers. DEMO-002 lives here (inverted admin check)."""

from __future__ import annotations

from demoapp.errors import PermissionDenied
from demoapp.models import User


def require_admin(user: User) -> bool:
    """Allow only administrators.

    DEMO-002: the baseline check is inverted, so non-admins pass while admins
    are rejected.
    """
    if user.role != "admin":
        raise PermissionDenied(f"{user.id} is not an administrator")
    return True
