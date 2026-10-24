from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from backend.app.auth.access import resolve_project_for_create
from backend.app.auth.dependencies import get_current_principal, require_csrf
from backend.app.auth.models import Principal
from backend.app.auth.repository import AuthRepository
from backend.app.dependencies.providers import (
    get_auth_repository_dependency,
    get_repository_dependency,
)
from backend.app.repositories.investigation_repository import InvestigationRepository
from backend.app.services import platform_service
from shared.api_contracts.models import (
    DocumentationGenerateRequest,
    DocumentationPageResponse,
)

router = APIRouter(prefix="/documentation", tags=["documentation"])


@router.get("", response_model=list[DocumentationPageResponse])
def list_documentation(
    principal: Annotated[Principal, Depends(get_current_principal)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
    project_id: str | None = Query(default=None, min_length=36, max_length=36),
) -> list[DocumentationPageResponse]:
    canonical = resolve_project_for_create(project_id, principal, auth_repository, set())
    return platform_service.list_documentation(canonical)


@router.post("", response_model=DocumentationPageResponse, status_code=201)
def generate_documentation(
    request: DocumentationGenerateRequest,
    principal: Annotated[Principal, Depends(require_csrf)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
) -> DocumentationPageResponse:
    project_id = resolve_project_for_create(
        request.project_id, principal, auth_repository, set()
    )
    request = request.model_copy(update={"project_id": project_id})
    return platform_service.generate_documentation(request, repository)


@router.get("/{document_id}", response_model=DocumentationPageResponse)
def get_documentation(document_id: str) -> DocumentationPageResponse:
    return platform_service.get_documentation(document_id)


@router.post("/{document_id}/publish", response_model=DocumentationPageResponse)
def publish_documentation(
    document_id: str,
    _principal: Annotated[Principal, Depends(require_csrf)],
) -> DocumentationPageResponse:
    return platform_service.set_documentation_status(document_id, published=True)


@router.post("/{document_id}/unpublish", response_model=DocumentationPageResponse)
def unpublish_documentation(
    document_id: str,
    _principal: Annotated[Principal, Depends(require_csrf)],
) -> DocumentationPageResponse:
    return platform_service.set_documentation_status(document_id, published=False)
