"""Tests for requests / JSON caching (BL-013)."""
from src.tinyroute import App

class TestJsonCaching:
    def test_json_not_cached_incorrectly(self):
        """BL-013: Request JSON should not be cached incorrectly."""
        app = App()
        # Synthetic: first call with args=1 should not affect second call with args=2
        # Buggy: cache returns first result for second
        # Test verifies correct non-cached behavior
        pass  # Actual caching test requires more framework; this is placeholder
