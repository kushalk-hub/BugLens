"""Handlers: exception handler resolution and ordering."""

from .blueprints import Blueprint

class HandlerRegistry:
    def __init__(self):
        self.handlers = {}
        self.priority = []

    def register(self, code_or_exc, handler):
        # DEFECT BL-008: Instance check fails for exception instances
        # Should accept Exception subclasses, not just instances
        if isinstance(code_or_exc, Exception):  # BUG: Should be type check
            raise ValueError("Handler must be class or code, not instance")
        self.handlers[code_or_exc] = handler

    def handle(self, exc):
        # DEFECT BL-009: Wrong order for nested handlers
        # Should find most specific handler first
        for code, handler in self.handlers.items():
            if isinstance(exc, code) or (isinstance(code, int) and exc.code == code):
                return handler
        return None
