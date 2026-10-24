import pytest

from demoapp.auth import require_admin
from demoapp.errors import PermissionDenied
from demoapp.models import User


def test_non_admin_is_rejected():
    """DEMO-002 regression: the admin check must reject non-admins."""
    user = User(id="u2", name="Grace", role="customer")
    with pytest.raises(PermissionDenied):
        require_admin(user)


def test_admin_is_allowed():
    assert require_admin(User(id="u1", name="Ada", role="admin")) is True
