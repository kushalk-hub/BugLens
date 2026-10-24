"""Deterministic bug-to-symbol localization (stdlib only, no LLM, no network).

Scores each indexed symbol by bug-term overlap across the symbol name, the
file path, and the symbol's readable source lines. A name match weighs more
than a file-path match, which weighs more than a body mention, so a vague
report whose only hits are passing body mentions stays below threshold and
yields ``[]`` instead of a guess. History ``affected_files`` are hints only:
they add a small ranking boost and are labelled as such, never as proof.
"""

from __future__ import annotations

import re
from pathlib import Path

from code_intelligence.parsing.ast_indexer import index_symbols
from code_intelligence.symbols.model import Symbol
from shared.api_contracts.models import (
    CodeLocation,
    HistoryMatch,
    InvestigationCreateRequest,
)

_TOKEN_SPLIT = re.compile(r"[^a-z0-9]+")
MIN_TERM_LEN = 3
MAX_CANDIDATES = 5
OVERLAP_THRESHOLD = 1.0
HISTORY_BOOST = 0.5
_NAME_WEIGHT = 2.0
_FILE_WEIGHT = 1.0
_SNIPPET_WEIGHT = 0.5

STOPWORDS = frozenset(
    {
        "about",
        "after",
        "again",
        "all",
        "and",
        "any",
        "are",
        "before",
        "between",
        "both",
        "can",
        "could",
        "did",
        "does",
        "during",
        "each",
        "few",
        "for",
        "from",
        "had",
        "has",
        "have",
        "here",
        "how",
        "into",
        "its",
        "just",
        "more",
        "most",
        "not",
        "off",
        "once",
        "only",
        "other",
        "out",
        "over",
        "own",
        "same",
        "should",
        "some",
        "such",
        "than",
        "that",
        "the",
        "their",
        "them",
        "then",
        "there",
        "these",
        "they",
        "this",
        "those",
        "too",
        "under",
        "very",
        "was",
        "were",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "will",
        "with",
        "would",
    }
)


def _tokenize(text: str) -> set[str]:
    """Lowercase alphanumeric terms of 3+ chars, minus English stopwords."""
    return {
        tok
        for tok in _TOKEN_SPLIT.split(text.lower())
        if len(tok) >= MIN_TERM_LEN and tok not in STOPWORDS
    }


def _bug_terms(bug: InvestigationCreateRequest) -> set[str]:
    parts = [bug.title, bug.description, bug.repro_steps or "", bug.stack_trace or ""]
    terms: set[str] = set()
    for part in parts:
        terms |= _tokenize(part)
    return terms


def _is_hint(symbol_path: str, hint_path: str) -> bool:
    """Suffix match so history entries stay valid across repo-root prefixes."""
    sym = symbol_path.strip().replace("\\", "/").lstrip("./")
    hint = hint_path.strip().replace("\\", "/").lstrip("./")
    if not sym or not hint:
        return False
    return sym == hint or sym.endswith("/" + hint) or hint.endswith("/" + sym)


def _history_hint(symbol_path: str, history: list[HistoryMatch] | None) -> bool:
    if not history:
        return False
    return any(
        _is_hint(symbol_path, affected) for match in history for affected in match.affected_files
    )


def _is_test_path(path: str) -> bool:
    """True for test modules; they stay candidates but never outrank source.

    A failing assertion is a symptom, not the defect site: when a report names
    both the test and the implementation, the implementation should be the
    first thing a reviewer inspects. Test files remain in the candidate list.
    """

    parts = path.replace("\\", "/").lower().split("/")
    if not parts:
        return False
    name = parts[-1]
    return "tests" in parts[:-1] or name.startswith("test_") or name.endswith("_test.py")


def _read_file_texts(
    file_paths: set[str],
    repo_path: str | Path | None = None,
) -> dict[str, str]:
    """Map each display path to its full file text, or "" when unreadable."""
    texts: dict[str, str] = {}
    for display in file_paths:
        try:
            path = Path(repo_path) / display if repo_path is not None else Path(display)
            texts[display] = path.read_text(encoding="utf-8").lower()
        except (OSError, UnicodeError):
            texts[display] = ""
    return texts


def _snippet_for(texts: dict[str, str], file_path: str, start: int | None, end: int | None) -> str:
    """Source lines for one symbol; "" when the file is unreadable."""
    text = texts.get(file_path, "")
    if not text or start is None:
        return ""
    lines = text.splitlines()
    return "\n".join(lines[start - 1 : end]) if start >= 1 else ""


def localize(
    bug: InvestigationCreateRequest,
    history: list[HistoryMatch] | None = None,
    repo_path: str | Path | None = None,
    symbols: list[Symbol] | None = None,
    allow_external_root: bool = False,
) -> list[CodeLocation]:
    """Rank indexed symbols against a bug report, or return ``[]``.

    A symbol becomes a candidate only when its term-overlap score reaches
    ``OVERLAP_THRESHOLD``; the history boost affects ranking alone and can
    never manufacture a candidate from zero term evidence. Exact score ties
    prefer the symbol whose file path shares more bug terms, since a named
    module is stronger evidence than a passing body mention.
    """
    terms = _bug_terms(bug)
    if not terms:
        return []
    if symbols is None:
        symbols = index_symbols(
            repo_path if repo_path is not None else Path.cwd(),
            allow_external_root=allow_external_root,
        )
    if not symbols:
        return []

    ranked: list[tuple[float, int, str, str, int, CodeLocation]] = []
    texts = _read_file_texts({s.file_path for s in symbols}, repo_path)

    ranked: list[tuple[float, int, str, str, int, CodeLocation]] = []
    for sym in symbols:
        name = sym.name.lower()
        file_path = sym.file_path.lower()
        snippet = _snippet_for(texts, sym.file_path, sym.start_line, sym.end_line)
        matched = {t for t in terms if t in name or t in file_path or t in snippet}
        score = sum(
            _NAME_WEIGHT if t in name else _FILE_WEIGHT if t in file_path else _SNIPPET_WEIGHT
            for t in matched
        )
        if score < OVERLAP_THRESHOLD:
            continue
        hint = _history_hint(sym.file_path, history)
        file_overlap = sum(1 for t in terms if t in file_path)
        reason = "matched terms: " + ", ".join(sorted(matched))
        if hint:
            reason += "; history hint; not proof"
        ranked.append(
            (
                score + (HISTORY_BOOST if hint else 0.0),
                file_overlap,
                sym.name,
                sym.file_path,
                sym.start_line or 0,
                CodeLocation(
                    file_path=sym.file_path,
                    symbol=sym.name,
                    start_line=sym.start_line,
                    end_line=sym.end_line,
                    reason=reason,
                ),
            )
        )
    ranked.sort(
        key=lambda row: (
            _is_test_path(row[3]),
            -row[0],
            -row[1],
            row[2],
            row[3],
            row[4],
        )
    )
    return [loc for _, _, _, _, _, loc in ranked[:MAX_CANDIDATES]]
