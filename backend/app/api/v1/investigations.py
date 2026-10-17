from typing import Annotated
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, status
from fastapi.responses import FileResponse

from backend.app.dependencies.providers import get_repository_dependency
from backend.app.repositories.investigation_repository import InvestigationRepository
from backend.app.services import investigation_service
from shared.api_contracts.models import (
    GraphifyMetaResponse,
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
    background_tasks: BackgroundTasks,
    request: InvestigationCreateRequest,
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
) -> InvestigationSummary:
    summary = investigation_service.create_investigation(request, repository)
    background_tasks.add_task(investigation_service.run_investigation_background, summary.id, request, repository)
    return summary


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


@router.get(
    "/investigations/{investigation_id}/graphify/meta",
    response_model=GraphifyMetaResponse,
)
def get_graphify_meta(
    investigation_id: str,
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
) -> GraphifyMetaResponse:
    canonical_id = investigation_service.parse_investigation_id(investigation_id)
    if repository.get(canonical_id) is None:
        from shared.errors import BugLensError, ErrorCode
        raise BugLensError(ErrorCode.NOT_FOUND, "Investigation not found.")
    return investigation_service.graphify_meta(canonical_id)


@router.get("/investigations/{investigation_id}/graphify", response_class=FileResponse)
def get_graphify(
    investigation_id: str,
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
):
    canonical_id = investigation_service.parse_investigation_id(investigation_id)
    if repository.get(canonical_id) is None:
        from shared.errors import BugLensError, ErrorCode
        raise BugLensError(ErrorCode.NOT_FOUND, "Investigation not found.")
    artifact = investigation_service.graphify_artifact(canonical_id, repository)
    return FileResponse(artifact, media_type="text/html")
