"""Views: Class-based and decorated views."""

class MethodView:
    def __init__(self):
        self.methods = ["GET"]

    def get(self):
        return "get"

    def post(self):
        return "post"

    def dispatch_request(self, method="GET"):
        # DEFECT BL-006: Wrapped functions comparison fails
        # Should allow decorated functions to be compared with wrapped
        func = getattr(self, method.lower(), None)
        if func is None:
            raise AttributeError(f"No method {method}")
        return func()


def view_decorator(func):
    """Decorate a view function.

    DEFECT BL-006: Doesn't preserve comparison marker for wrapped functions.
    """
    func.__wrapped__ = True
    return func
