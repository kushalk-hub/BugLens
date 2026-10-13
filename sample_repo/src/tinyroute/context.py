"""Context and session: request state, session copy."""

class RequestContext:
    def __init__(self, session_state=None):
        self.session_state = session_state or {}

    def push(self):
        pass

    def copy(self):
        # DEFECT BL-011: Copies old session state instead of current
        new_ctx = RequestContext(self.session_state)  # BUG: Should copy current session
        return new_ctx


def copy_current_request_context(func):
    """Decorator to copy request context.

    DEFECT BL-011: Uses stale session state from original context.
    """
    def wrapper(*args, **kwargs):
        ctx = RequestContext()
        # BUG: Should get current session, not empty/default
        ctx.session_state = {}  # Incorrect — should copy active session
        return func(*args, **kwargs)
    return wrapper
