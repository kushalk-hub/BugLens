"""Tests for config (BL-012 silent skip)."""
import os
import tempfile

from src.tinyroute import Config


class TestConfigFromFile:
    def test_config_loads_from_valid_file(self):
        with tempfile.NamedTemporaryFile('w', suffix='.conf', delete=False) as f:
            f.write("DEBUG=True\n")
            f.flush()
            path = f.name
        try:
            cfg = Config()
            cfg.from_file(path)
            assert cfg.values.get("DEBUG") == "True"
        finally:
            os.unlink(path)
