"""Reference fix for tinyroute blueprints module."""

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
    """Fixed: Child inherits parent prefix correctly."""
    combined_prefix = parent.url_prefix + (url_prefix or "")
    child.url_prefix = combined_prefix
    # FIX: Propagate combined prefix to child's routes
    for rule in list(child.routes.keys()):
        new_rule = combined_prefix + rule
        child.routes[new_rule] = child.routes.pop(rule)
    # FIX: Merge child routes into parent so app.register_blueprint sees them
    parent.routes.update(child.routes)
    parent.child_blueprints.append(child)
    return child