"""GET /api/v1/metrics: honest aggregate counts over real investigations."""

from typing import Annotated

from fastapi import APIRouter, Depends

from backend.app.dependencies.providers import get_repository_dependency
from backend.app.services.metrics_service import build_metrics
from backend.app.repositories.investigation_repository import InvestigationRepository
from shared.api_contracts.models import MetricsResponse

router = APIRouter()


@router.get("/metrics", response_model=MetricsResponse)
def get_metrics(
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
) -> MetricsResponse:
    """Aggregated counts; an empty database returns an honest zero-valued 200."""
    return build_metrics(repository)
