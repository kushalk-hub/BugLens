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

    DEFECT (BL-001): Child blueprint doesn't inherit parent url_prefix.
    When child.routes has entries, they should include parent prefix.
    But currently child.routes remain at root level.
    """
    # DEFECT: Should combine prefixes but doesn't
    combined_prefix = parent.url_prefix + (url_prefix or "")
    # BUG: We don't apply combined_prefix to child's registered routes
    child.url_prefix = combined_prefix
    parent.child_blueprints.append(child)
    # BUG: We don't propagate prefix to child.routes keys
    return child
