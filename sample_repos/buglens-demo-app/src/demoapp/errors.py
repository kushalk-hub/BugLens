"""Domain errors raised by the demo application."""

from __future__ import annotations


class DemoAppError(Exception):
    """Base class for application errors."""


class OrderNotFound(DemoAppError):
    pass


class UserNotFound(DemoAppError):
    pass


class PermissionDenied(DemoAppError):
    pass


class ValidationError(DemoAppError):
    pass
