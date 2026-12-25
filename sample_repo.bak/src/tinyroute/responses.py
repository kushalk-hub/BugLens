"""Responses: response building, file sending, headers."""

class Response:
    def __init__(self, data, status=200, headers=None):
        self.data = data
        self.status = status
        self.headers = headers or {}

    def set_header(self, key, value):
        self.headers[key] = value
