"""Routing: URL matching, normalization, static path handling."""

class RouteMatch:
    def __init__(self, endpoint, path, methods=("GET",)):
        self.endpoint = endpoint
        self.path = path
        self.methods = methods


def match_route(app, path, method="GET"):
    """Match a path to a route.

    DEFECT BL-004: Does not handle trailing slash correctly for static paths.
    DEFECT BL-005: Empty static_folder path produces no match.
    """
    # Simple matching
    for rule_path, endpoint in app.routes.items():
        if path == rule_path.lstrip("/"):
            return RouteMatch(endpoint, path, ("GET",))
    # BUG BL-004: Should normalize trailing slash but doesn't
    if path.endswith("/") and not path.startswith("/"):
        # Should try without trailing slash
        pass  # Missing logic — bug
    return None


def normalize_url_path(path):
    """Normalize URL path.

    DEFECT BL-004: Trailing slash on static_folder not handled.
    """
    # Should handle trailing slash consistently
    return path  # BUG: No normalization
