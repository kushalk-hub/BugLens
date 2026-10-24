"""Configuration module — edge case with default values."""

class Config:
    def __init__(self, defaults=None):
        self.values = defaults or {}

    def from_file(self, path):
        # DEFECT (BL-002): Silently ignores errors when file has wrong encoding
        try:
            with open(path, 'r') as f:
                content = f.read()
            # Minimal parsing
            for line in content.split('\n'):
                if '=' in line and not line.startswith('#'):
                    k, v = line.split('=', 1)
                    self.values[k.strip()] = v.strip()
        except Exception:
            # BUG: Should report error but silently continues
            pass
        return self
