"""Generation and validation of synthetic long-form knowledge pages."""

from retrieval.synthetic.render import render_confluence, render_rca
from retrieval.synthetic.validation import (
    ValidationResult,
    count_words,
    section_headings,
    validate_document,
)

__all__ = [
    "ValidationResult",
    "count_words",
    "render_confluence",
    "render_rca",
    "section_headings",
    "validate_document",
]
