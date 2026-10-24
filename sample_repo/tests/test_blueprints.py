"""Tests for blueprints (BL-001 regression test — expected to fail on buggy baseline)."""
import pytest
from src.tinyroute import App, Blueprint, register_blueprint


class TestNestedBlueprintPrefix:
    def test_child_inherits_parent_prefix(self):
        """BL-001 regression: child should inherit parent url_prefix."""
        parent = Blueprint("parent", url_prefix="/shop")
        child = Blueprint("child")
        child.route("/items")(lambda: "items")

        app = App()
        register_blueprint(parent, child)
        app.register_blueprint(parent)

        # Expected: /shop/items (parent prefix + child route)
        # Buggy: /items (parent prefix lost)
        result = app.url_for("items")
        assert result == "/shop/items", f"Expected /shop/items, got {result}"

    def test_child_route_registered_with_combined_prefix(self):
        parent = Blueprint("parent", url_prefix="/api")
        child = Blueprint("child")
        child.route("/users")(lambda: "users")

        app = App()
        register_blueprint(parent, child)
        app.register_blueprint(parent)

        routes = list(app.routes.keys())
        assert any("/api/users" in r for r in routes), f"Route /api/users not found in {routes}"
