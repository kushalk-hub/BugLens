"""Public localization seam for the request path (stdlib only, no LLM, no network).

Resolves the repository path ONLY from the ``SAMPLE_REPO_PATH`` environment
variable. When it is unset or not a directory, returns ``[]`` immediately so
backend tests stay hermetic. Never raises: any failure degrades to ``[]``.
"""

from __future__ import annotations

import logging
import os

from shared.api_contracts.models import CodeLocation, HistoryMatch, InvestigationCreateRequest

logger = logging.getLogger(__name__)


def localize(
    request: InvestigationCreateRequest,
    matches: list[HistoryMatch],
    *,
    repo_path: str | None = None,
) -> list[CodeLocation]:
    """Rank indexed symbols against a bug report, or return ``[]``."""

    repo_path = repo_path or os.environ.get("SAMPLE_REPO_PATH")
    if not repo_path or not os.path.isdir(repo_path):
        return []
    try:
        from code_intelligence.symbols.localize import localize as _localize

        return list(
            _localize(
                request,
                history=matches,
                repo_path=repo_path,
                allow_external_root=repo_path is not None,
            )
        )
    except Exception:
        logger.exception("Code localization failed; continuing without locations.")
        return []
