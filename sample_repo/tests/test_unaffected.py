"""Tests confirming unrelated functionality passes."""
from src.tinyroute import App, Blueprint


def test_app_creation():
    app = App()
    assert app is not None


def test_blueprint_route():
    bp = Blueprint("test")
    bp.route("/hello")(lambda: "hello")
    assert "/hello" in bp.routes
