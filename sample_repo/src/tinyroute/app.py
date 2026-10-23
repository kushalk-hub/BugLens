"""Application module — route lookup and blueprints."""

from .blueprints import Blueprint, register_blueprint

class App:
    def __init__(self, url_prefix=""):
        self.url_prefix = url_prefix
        self.blueprints = {}
        self.routes = {}
        # DEFECT (BL-002): Shared registry state across instances
        self._route_registry = App._shared_registry  # BUG: uses class-level shared dict

    # BUG: Class-level shared state causes duplication across instances
    _shared_registry = {}

    def register_blueprint(self, blueprint):
        self.blueprints[blueprint.name] = blueprint
        for rule, func in blueprint.routes.items():
            # register_blueprint(parent, child) merges child routes onto the
            # parent already keyed by the parent's prefix ("/shop/items"), so
            # only prepend the prefix to bare rules ("/items").
            if blueprint.url_prefix and rule.startswith(blueprint.url_prefix + "/"):
                full_path = self.url_prefix + rule
            else:
                full_path = self.url_prefix + blueprint.url_prefix + rule
            self.routes[full_path] = func

    def url_for(self, endpoint, **kwargs):
        # Simple lookup
        for path, func in self.routes.items():
            if endpoint in path or endpoint == func.__name__:
                return path
        return None


def create_app():
    return App()
