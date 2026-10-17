"""Blueprints module — nested registration with intentional defects."""

class Blueprint:
    def __init__(self, name, url_prefix=None):
        self.name = name
        self.url_prefix = url_prefix or ""
        self.routes = {}
        self.child_blueprints = []

    def route(self, rule):
        def decorator(func):
            self.routes[rule] = func
            return func
        return decorator


def register_blueprint(parent, child, url_prefix=None):
    """Register a child blueprint with a parent.

    The child inherits the parent's url_prefix (BL-001 fix): its routes are
    re-keyed under the combined prefix directly on the parent, so an App that
    registers the parent sees e.g. ``/shop/items``.
    """
    combined_prefix = parent.url_prefix + (url_prefix or "")
    child.url_prefix = combined_prefix
    parent.child_blueprints.append(child)
    for rule, func in child.routes.items():
        parent.routes[combined_prefix + rule] = func
    return child
