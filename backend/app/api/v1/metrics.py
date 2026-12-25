"""GET /api/v1/metrics: honest aggregate counts over real investigations."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from backend.app.auth.access import resolve_project_for_create
from backend.app.auth.dependencies import get_current_principal
from backend.app.auth.models import Principal
from backend.app.auth.repository import AuthRepository
from backend.app.dependencies.providers import (
    get_auth_repository_dependency,
    get_repository_dependency,
)
from backend.app.repositories.investigation_repository import InvestigationRepository
from backend.app.services.metrics_service import build_metrics
from shared.api_contracts.models import MetricsResponse

router = APIRouter()


@router.get("/metrics", response_model=MetricsResponse)
def get_metrics(
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
    principal: Annotated[Principal, Depends(get_current_principal)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
    project_id: str | None = Query(default=None, min_length=36, max_length=36),
) -> MetricsResponse:
    """Project-scoped aggregates; an empty project returns an honest zero-valued 200."""
    project_id = resolve_project_for_create(project_id, principal, auth_repository, set())
    return build_metrics(repository, project_id)
