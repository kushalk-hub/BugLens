from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from fastapi.responses import FileResponse

from backend.app.auth.access import authorize_investigation, resolve_project_for_create
from backend.app.auth.dependencies import get_current_principal, require_csrf
from backend.app.auth.models import Principal, ProjectRole
from backend.app.auth.repository import AuthRepository
from backend.app.dependencies.providers import (
    get_auth_repository_dependency,
    get_repository_dependency,
)
from backend.app.repositories.investigation_repository import InvestigationRepository
from backend.app.services import investigation_service
from shared.api_contracts.models import (
    DraftPRRequest,
    DraftPRResponse,
    GraphifyMetaResponse,
    ImpactAnalysisResponse,
    InvestigationCreateRequest,
    InvestigationListItem,
    InvestigationStatusResponse,
    InvestigationSummary,
    PatchProposalRequest,
    PatchProposalResponse,
    ReportResponse,
    ReviewDecisionRequest,
    ReviewDecisionResponse,
    VerificationRequest,
    VerificationResponse,
)
from shared.enums.status import InvestigationStatus, VerificationStatus

router = APIRouter(tags=["investigations"])


@router.get("/investigations", response_model=list[InvestigationListItem])
def list_investigations(
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
    principal: Annotated[Principal, Depends(get_current_principal)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
    project_id: str | None = Query(default=None, min_length=36, max_length=36),
) -> list[InvestigationListItem]:
    canonical_project_id = resolve_project_for_create(
        project_id, principal, auth_repository, set()
    )
    return [
        InvestigationListItem(
            id=record.id,
            project_id=record.project_id,
            title=record.title,
            status=InvestigationStatus(record.status),
            verification_status=(
                VerificationStatus(record.verification_status)
                if record.verification_status else None
            ),
            repo_url=record.repo_url,
            commit_sha=record.commit_sha,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )
        for record in repository.list_records(project_id=canonical_project_id)
    ]


@router.post(
    "/investigations",
    response_model=InvestigationSummary,
    status_code=status.HTTP_201_CREATED,
)
def create_investigation(
    background_tasks: BackgroundTasks,
    request: InvestigationCreateRequest,
    principal: Annotated[Principal, Depends(require_csrf)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
) -> InvestigationSummary:
    project_id = resolve_project_for_create(
        request.project_id,
        principal,
        auth_repository,
        {
            ProjectRole.ADMIN,
            ProjectRole.PROJECT_MANAGER,
            ProjectRole.DEVELOPER,
            ProjectRole.QA_ENGINEER,
        },
    )
    request = request.model_copy(update={"project_id": project_id})
    summary = investigation_service.create_investigation(request, repository)
    background_tasks.add_task(
        investigation_service.run_investigation_background, summary.id, request, repository
    )
    return summary


@router.get(
    "/investigations/{investigation_id}",
    response_model=InvestigationStatusResponse,
)
def get_investigation(
    investigation_id: str,
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
    principal: Annotated[Principal, Depends(get_current_principal)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> InvestigationStatusResponse:
    canonical_id = authorize_investigation(
        investigation_id, principal, auth_repository, repository
    )
    return investigation_service.get_investigation(canonical_id, repository)


@router.get(
    "/investigations/{investigation_id}/report",
    response_model=ReportResponse,
)
def get_report(
    investigation_id: str,
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
    principal: Annotated[Principal, Depends(get_current_principal)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> ReportResponse:
    canonical_id = authorize_investigation(
        investigation_id, principal, auth_repository, repository
    )
    return investigation_service.get_investigation_report(canonical_id, repository)


@router.get(
    "/investigations/{investigation_id}/graphify/meta",
    response_model=GraphifyMetaResponse,
)
def get_graphify_meta(
    investigation_id: str,
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
    principal: Annotated[Principal, Depends(get_current_principal)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> GraphifyMetaResponse:
    canonical_id = authorize_investigation(
        investigation_id, principal, auth_repository, repository
    )
    if repository.get(canonical_id) is None:
        from shared.errors import BugLensError, ErrorCode
        raise BugLensError(ErrorCode.NOT_FOUND, "Investigation not found.")
    return investigation_service.graphify_meta(canonical_id)


@router.get("/investigations/{investigation_id}/graphify", response_class=FileResponse)
def get_graphify(
    investigation_id: str,
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
    principal: Annotated[Principal, Depends(get_current_principal)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
):
    canonical_id = authorize_investigation(
        investigation_id, principal, auth_repository, repository
    )
    if repository.get(canonical_id) is None:
        from shared.errors import BugLensError, ErrorCode
        raise BugLensError(ErrorCode.NOT_FOUND, "Investigation not found.")
    artifact = investigation_service.graphify_artifact(canonical_id, repository)
    return FileResponse(artifact, media_type="text/html")


@router.post(
    "/investigations/{investigation_id}/verify",
    response_model=VerificationResponse,
)
def verify_investigation(
    investigation_id: str,
    request: VerificationRequest,
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
    principal: Annotated[Principal, Depends(require_csrf)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> VerificationResponse:
    canonical_id = authorize_investigation(
        investigation_id, principal, auth_repository, repository,
        {
            ProjectRole.ADMIN,
            ProjectRole.PROJECT_MANAGER,
            ProjectRole.DEVELOPER,
            ProjectRole.QA_ENGINEER,
        },
    )
    return investigation_service.verify_investigation(canonical_id, request, repository)


@router.post(
    "/investigations/{investigation_id}/propose",
    response_model=PatchProposalResponse,
)
def propose_patch(
    investigation_id: str,
    request: PatchProposalRequest,
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
    principal: Annotated[Principal, Depends(require_csrf)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> PatchProposalResponse:
    canonical_id = authorize_investigation(
        investigation_id, principal, auth_repository, repository,
        {ProjectRole.ADMIN, ProjectRole.PROJECT_MANAGER, ProjectRole.DEVELOPER},
    )
    return investigation_service.propose_patch(canonical_id, request, repository)


@router.get(
    "/investigations/{investigation_id}/impact",
    response_model=ImpactAnalysisResponse,
)
def get_impact(
    investigation_id: str,
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
    principal: Annotated[Principal, Depends(get_current_principal)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> ImpactAnalysisResponse:
    canonical_id = authorize_investigation(
        investigation_id, principal, auth_repository, repository
    )
    return investigation_service.analyze_investigation_impact(canonical_id, repository)


@router.post(
    "/investigations/{investigation_id}/review",
    response_model=ReviewDecisionResponse,
)
def record_review(
    investigation_id: str,
    request: ReviewDecisionRequest,
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
    principal: Annotated[Principal, Depends(require_csrf)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> ReviewDecisionResponse:
    canonical_id = authorize_investigation(
        investigation_id, principal, auth_repository, repository,
        {
            ProjectRole.ADMIN,
            ProjectRole.PROJECT_MANAGER,
            ProjectRole.DEVELOPER,
            ProjectRole.QA_ENGINEER,
        },
    )
    return investigation_service.record_investigation_review(
        canonical_id,
        request,
        repository,
        reviewer_email=principal.email,
        reviewer_user_id=principal.user_id,
    )


@router.post(
    "/investigations/{investigation_id}/draft-pr",
    response_model=DraftPRResponse,
)
def create_draft_pr(
    investigation_id: str,
    request: DraftPRRequest,
    repository: Annotated[InvestigationRepository, Depends(get_repository_dependency)],
    principal: Annotated[Principal, Depends(require_csrf)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> DraftPRResponse:
    canonical_id = authorize_investigation(
        investigation_id, principal, auth_repository, repository,
        {ProjectRole.ADMIN, ProjectRole.PROJECT_MANAGER, ProjectRole.DEVELOPER},
    )
    return investigation_service.create_investigation_draft_pr(canonical_id, request, repository)
