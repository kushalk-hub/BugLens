from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status

from backend.app.auth.access import canonical_project_id
from backend.app.auth.dependencies import get_current_principal, require_csrf, require_project_role
from backend.app.auth.models import LEGACY_PROJECT_ID, Principal, ProjectRole
from backend.app.auth.repository import AuthRepository
from backend.app.auth.schemas import (
    ProjectAccessResponse,
    ProjectCreateRequest,
    ProjectMemberRequest,
)
from backend.app.core.config import get_settings
from backend.app.dependencies.providers import (
    get_auth_repository_dependency,
    get_repository_dependency,
)
from backend.app.repositories.investigation_repository import InvestigationRepository
from shared.api_contracts.models import ReviewQueueItem
from shared.enums.status import InvestigationStatus, ReviewDecision
from shared.errors import BugLensError, ErrorCode

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectAccessResponse])
def list_projects(
    principal: Annotated[Principal, Depends(get_current_principal)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> list[ProjectAccessResponse]:
    if not get_settings().auth_enabled:
        # Demo mode: the singleton legacy project is available to everyone and
        # the synthetic principal id is not a UUID, so it must never be used in
        # a project_members lookup.
        project = auth_repository.get_project(LEGACY_PROJECT_ID)
        return [
            ProjectAccessResponse(
                id=LEGACY_PROJECT_ID,
                name=project.name if project else "Legacy BugLens Project",
                slug=project.slug if project else "legacy",
                role=ProjectRole.ADMIN,
            )
        ]
    return [
        ProjectAccessResponse(id=p.id, name=p.name, slug=p.slug, role=role)
        for p, role in auth_repository.list_projects(principal.user_id)
    ]


@router.post("", response_model=ProjectAccessResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    request: ProjectCreateRequest,
    principal: Annotated[Principal, Depends(require_csrf)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> ProjectAccessResponse:
    if auth_repository.get_role(LEGACY_PROJECT_ID, principal.user_id) is not ProjectRole.ADMIN:
        raise BugLensError(
            ErrorCode.UNAUTHORIZED, "An administrator role is required.", http_status=403
        )
    try:
        project = auth_repository.create_project(request.name, request.slug)
    except ValueError as exc:
        raise BugLensError(ErrorCode.CONFLICT, "Project slug is already in use.") from exc
    auth_repository.add_member(project.id, principal.user_id, ProjectRole.ADMIN)
    return ProjectAccessResponse(
        id=project.id, name=project.name, slug=project.slug, role=ProjectRole.ADMIN
    )


@router.post("/{project_id}/members", status_code=status.HTTP_204_NO_CONTENT)
def add_project_member(
    project_id: str,
    request: ProjectMemberRequest,
    principal: Annotated[Principal, Depends(require_csrf)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> None:
    canonical_id = canonical_project_id(project_id)
    actor_role = require_project_role(
        canonical_id,
        principal,
        auth_repository,
        {ProjectRole.ADMIN, ProjectRole.PROJECT_MANAGER},
    )
    user = auth_repository.find_user_by_email(str(request.email))
    if user is None:
        raise BugLensError(ErrorCode.NOT_FOUND, "User not found.")
    if actor_role is ProjectRole.PROJECT_MANAGER and request.role in {
        ProjectRole.ADMIN,
        ProjectRole.PROJECT_MANAGER,
    }:
        raise BugLensError(
            ErrorCode.UNAUTHORIZED,
            "Project managers cannot grant elevated roles.",
            http_status=403,
        )
    auth_repository.add_member(canonical_id, user.id, request.role)


@router.get("/{project_id}/review-queue", response_model=list[ReviewQueueItem])
def get_review_queue(
    project_id: str,
    principal: Annotated[Principal, Depends(get_current_principal)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
) -> list[ReviewQueueItem]:
    canonical_id = canonical_project_id(project_id)
    require_project_role(canonical_id, principal, auth_repository)
    items = []
    for record in repository.list_records(project_id=canonical_id):
        if record.status in {"PENDING", "RUNNING"}:
            continue
        review = repository.get_review_decision(record.id)
        decision = ReviewDecision(review["decision"]) if review else ReviewDecision.PENDING
        if decision in {ReviewDecision.APPROVED, ReviewDecision.REJECTED}:
            continue
        items.append(
            ReviewQueueItem(
                investigation_id=record.id,
                project_id=canonical_id,
                title=record.title,
                status=InvestigationStatus(record.status),
                decision=decision,
                created_at=record.created_at,
                updated_at=record.updated_at,
            )
        )
    return items

