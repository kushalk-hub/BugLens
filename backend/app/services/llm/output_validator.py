"""Output validation for local GPT-2 drafts."""
from __future__ import annotations


def validate_draft(text: str) -> tuple[bool, str, str]:
    clean = (text or "").strip()
    if not clean:
        return False, "", "Empty generation"
    # Remove repeated whitespace and reject degenerate loops.
    lines = [line.strip() for line in clean.splitlines() if line.strip()]
    if not lines:
        return False, "", "No content lines"
    unique = set(lines)
    if len(lines) >= 4 and len(unique) / len(lines) < 0.4:
        return False, "", "Repetitive or malformed output"
    clean = "\n".join(lines)[:1600]
    return True, clean, "valid"
