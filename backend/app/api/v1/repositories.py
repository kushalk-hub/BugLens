from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status

from backend.app.auth.access import resolve_project_for_create
from backend.app.auth.dependencies import get_current_principal, require_csrf
from backend.app.auth.models import Principal
from backend.app.auth.repository import AuthRepository
from backend.app.dependencies.providers import get_auth_repository_dependency
from backend.app.services import platform_service
from shared.api_contracts.models import (
    RepositoryCreateRequest,
    RepositoryResponse,
)

router = APIRouter(prefix="/repositories", tags=["repositories"])


@router.get("", response_model=list[RepositoryResponse])
def list_repositories(
    principal: Annotated[Principal, Depends(get_current_principal)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
    project_id: str | None = Query(default=None, min_length=36, max_length=36),
) -> list[RepositoryResponse]:
    canonical = resolve_project_for_create(project_id, principal, auth_repository, set())
    return platform_service.list_repositories(canonical)


@router.post("", response_model=RepositoryResponse, status_code=status.HTTP_201_CREATED)
def register_repository(
    request: RepositoryCreateRequest,
    background_tasks: BackgroundTasks,
    principal: Annotated[Principal, Depends(require_csrf)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> RepositoryResponse:
    project_id = resolve_project_for_create(
        request.project_id, principal, auth_repository, set()
    )
    repository = platform_service.register_repository(request, project_id)
    background_tasks.add_task(platform_service.index_repository, repository.id)
    return repository


@router.get("/{repository_id}", response_model=RepositoryResponse)
def get_repository(repository_id: str) -> RepositoryResponse:
    return platform_service.get_repository(repository_id)


@router.post("/{repository_id}/index", response_model=RepositoryResponse)
def reindex_repository(
    repository_id: str,
    background_tasks: BackgroundTasks,
    _principal: Annotated[Principal, Depends(require_csrf)],
) -> RepositoryResponse:
    repository = platform_service.get_repository(repository_id)
    background_tasks.add_task(platform_service.index_repository, repository.id)
    return repository
