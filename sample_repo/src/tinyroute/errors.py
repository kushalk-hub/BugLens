"""Error handling module — handler ordering with defect."""

class ErrorHandler:
    def __init__(self):
        self.handlers = {}
        self.default_handler = None

    def register(self, code, handler):
        # DEFECT (BL-003 reference): Handlers registered in wrong order
        # Should use sorted/ordered insertion, but uses simple dict
        self.handlers[code] = handler
        # BUG: We don't maintain insertion order correctly for prioritized lookup

    def handle(self, code):
        # Should look up most specific first, then default
        if code in self.handlers:
            return self.handlers[code]
        if self.default_handler:
            return self.default_handler
        return None
