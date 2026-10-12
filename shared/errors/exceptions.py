"""The single exception type modules should raise for expected failures.

The FastAPI layer registers a handler that converts ``BugLensError`` into the
documented error envelope (see ``docs/api/API_CONTRACTS.md`` §2).
"""

from __future__ import annotations

from shared.errors.codes import ERROR_HTTP_STATUS, ErrorCode


class BugLensError(Exception):
    """A domain error with a stable code and HTTP status."""

    def __init__(
        self,
        code: ErrorCode,
        message: str,
        details: list[dict] | None = None,
        http_status: int | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or []
        self.http_status = http_status or ERROR_HTTP_STATUS.get(code, 500)

    def to_dict(self) -> dict:
        return {
            "error": {
                "code": self.code.value,
                "message": self.message,
                "details": self.details,
            }
        }
