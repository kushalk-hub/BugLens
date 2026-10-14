from typing import Annotated

from fastapi import APIRouter, Depends, status

from backend.app.dependencies.providers import get_repository_dependency
from backend.app.repositories.investigation_repository import InvestigationRepository
from backend.app.services import investigation_service
from shared.api_contracts.models import (
    InvestigationCreateRequest,
    InvestigationStatusResponse,
    InvestigationSummary,
    ReportResponse,
)

router = APIRouter(tags=["investigations"])


@router.post(
    "/investigations",
    response_model=InvestigationSummary,
    status_code=status.HTTP_201_CREATED,
)
def create_investigation(
    request: InvestigationCreateRequest,
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
) -> InvestigationSummary:
    return investigation_service.create_investigation(request, repository)


@router.get(
    "/investigations/{investigation_id}",
    response_model=InvestigationStatusResponse,
)
def get_investigation(
    investigation_id: str,
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
) -> InvestigationStatusResponse:
    canonical_id = investigation_service.parse_investigation_id(investigation_id)
    return investigation_service.get_investigation(canonical_id, repository)


@router.get(
    "/investigations/{investigation_id}/report",
    response_model=ReportResponse,
)
def get_report(
    investigation_id: str,
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
) -> ReportResponse:
    canonical_id = investigation_service.parse_investigation_id(investigation_id)
    return investigation_service.get_investigation_report(canonical_id, repository)
