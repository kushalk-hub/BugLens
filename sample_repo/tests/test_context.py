"""Tests for context/session (BL-011 stale session copy)."""
from src.tinyroute import App
from src.tinyroute.context import RequestContext, copy_current_request_context

class TestContextSession:
    def test_copy_has_current_session(self):
        """BL-011: Copied context should have current session state."""
        original = RequestContext({"user": "alice"})
        copied = original.copy()
        # Buggy: copied has empty/default session instead of {"user":"alice"}
        assert copied.session_state.get("user") == "alice", f"Expected session copied, got {copied.session_state}"
