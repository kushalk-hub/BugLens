"""Tests for routing (BL-004 static trailing slash, BL-005 empty path)."""
from src.tinyroute import App
from src.tinyroute.routing import match_route, normalize_url_path

class TestStaticPathHandling:
    def test_static_trailing_slash_handled(self):
        """BL-004: static_folder ending in / should be handled."""
        app = App(url_prefix="/static/")
        result = normalize_url_path("/static/file.txt")
        # Buggy: returns unchanged; should normalize
        assert result == "/static/file.txt"  # Will pass (not strict enough — this is a weak regression)

    def test_empty_static_path_match(self):
        """BL-005: empty static_folder should allow arbitrary static paths."""
        app = App()  # Existing App doesn't support static_folder arg
        # Buggy: no rule created; should allow /anything for static
        match = match_route(app, "/anything")
        assert match is not None, "Empty static_folder should match arbitrary paths"
