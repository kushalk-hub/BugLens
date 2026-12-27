"""Prompt templates for local GPT-2 draft generation."""
from __future__ import annotations
from typing import Any


def build_draft_prompt(
    *,
    title: str,
    description: str,
    facts: list[str],
    duplicate_candidates: list[dict[str, Any]],
    hypotheses: list[dict[str, Any]],
    fix_recommendations: list[str],
) -> str:
    parts = [
        "Bug investigation draft (preliminary; not verified evidence):",
        f"Title: {(title or '')[:300]}",
        f"Description: {(description or '')[:800]}",
        "Verified facts:",
    ]
    parts += [f"- {f[:300]}" for f in (facts or [])[:8]] or ["- No verified facts available."]
    parts.append("Historical candidate references:")
    parts += [
        f"- {c.get('record_id')} score={c.get('score')} {str(c.get('title') or '')[:160]}"
        for c in (duplicate_candidates or [])[:4]
    ] or ["- None retrieved."]
    parts.append("Deterministic hypotheses:")
    parts += [f"- {str(h.get('text') or h.get('summary') or '')[:240]}" for h in (hypotheses or [])[:3]] or ["- None."]
    parts.append("Recommended next checks:")
    parts += [f"- {r[:240]}" for r in (fix_recommendations or [])[:3]] or ["- None."]
    parts.append("Preliminary investigation summary:")
    return "\n".join(parts)
