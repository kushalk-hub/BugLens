"""Evidence search endpoint.

``POST /api/v1/search`` exposes the hybrid pipeline directly so clients (and
the frontend) can query history without creating an investigation first.
"""

from __future__ import annotations

from fastapi import APIRouter

from backend.app.services.search_service import run_search
from shared.api_contracts.models import SearchRequest, SearchResponse

router = APIRouter(tags=["search"])


@router.post("/search", response_model=SearchResponse)
def search(request: SearchRequest) -> SearchResponse:
    return run_search(request)
