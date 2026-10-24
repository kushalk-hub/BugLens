"""Evidence search endpoint.

``POST /api/v1/search`` exposes the hybrid pipeline directly so clients (and
the frontend) can query history without creating an investigation first.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from backend.app.auth.access import resolve_project_for_create
from backend.app.auth.dependencies import get_current_principal, require_csrf
from backend.app.auth.models import Principal, ProjectRole
from backend.app.auth.repository import AuthRepository
from backend.app.dependencies.providers import get_auth_repository_dependency
from backend.app.services.search_service import run_search
from shared.api_contracts.models import SearchRequest, SearchResponse

router = APIRouter(tags=["search"])


@router.post("/search", response_model=SearchResponse)
def search(
    request: SearchRequest,
    principal: Annotated[Principal, Depends(require_csrf)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> SearchResponse:
    project_id = resolve_project_for_create(
        request.project_id,
        principal,
        auth_repository,
        set(ProjectRole),
    )
    request = request.model_copy(update={"project_id": project_id})
    return run_search(request)
