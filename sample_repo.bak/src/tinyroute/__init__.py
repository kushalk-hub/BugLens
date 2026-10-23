"""TinyRoute — small synthetic routing framework for BugLens benchmark."""

from .app import App
from .blueprints import Blueprint, register_blueprint
from .errors import ErrorHandler
from .config import Config

__version__ = "0.1.0"
__all__ = ["App", "Blueprint", "register_blueprint", "ErrorHandler", "Config"]
