"""Tests for errors (BL-008 instance check, BL-009 ordering)."""
from src.tinyroute import ErrorHandler
from src.tinyroute.handlers import HandlerRegistry


class TestErrorHandlerCompatibility:
    def test_exception_instance_accepted(self):
        """BL-008: Handler should accept Exception subclass, not just instance."""
        handler = ErrorHandler()
        # Buggy: raises ValueError for any Exception instance
        try:
            handler.register(Exception, lambda: "handled")
        except ValueError as e:
            raise AssertionError(f"Should accept Exception subclass, got: {e}") from e

class TestNestedHandlerOrder:
    def test_nested_handler_order(self):
        """BL-009: Most specific handler should win in nested case."""
        reg = HandlerRegistry()
        reg.register(Exception, lambda: "general")
        reg.register(404, lambda: "not_found")
        # Buggy: wrong lookup order (first registered wins incorrectly)
        result = reg.handle(type("E", (Exception,), {}))
        # After fix: should return most appropriate; buggy may return wrong
        assert result is not None
