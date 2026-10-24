from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from backend.app.auth.access import resolve_project_for_create
from backend.app.auth.dependencies import get_current_principal, require_csrf
from backend.app.auth.models import Principal
from backend.app.auth.repository import AuthRepository
from backend.app.dependencies.providers import get_auth_repository_dependency
from backend.app.services import platform_service
from shared.api_contracts.models import RiskAnalysisResponse, RiskAnalyzeRequest

router = APIRouter(prefix="/risk", tags=["risk"])


@router.get("", response_model=list[RiskAnalysisResponse])
def list_risk_analyses(
    principal: Annotated[Principal, Depends(get_current_principal)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
    project_id: str | None = Query(default=None, min_length=36, max_length=36),
) -> list[RiskAnalysisResponse]:
    canonical = resolve_project_for_create(project_id, principal, auth_repository, set())
    return platform_service.list_risk_analyses(canonical)


@router.post("/analyze", response_model=RiskAnalysisResponse, status_code=201)
def analyze_risk(
    request: RiskAnalyzeRequest,
    principal: Annotated[Principal, Depends(require_csrf)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> RiskAnalysisResponse:
    project_id = resolve_project_for_create(
        request.project_id, principal, auth_repository, set()
    )
    request = request.model_copy(update={"project_id": project_id})
    return platform_service.analyze_risk(request)
