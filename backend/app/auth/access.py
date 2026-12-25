from __future__ import annotations

from uuid import UUID

from backend.app.auth.dependencies import require_project_role
from backend.app.auth.models import Principal, ProjectRole
from backend.app.auth.repository import AuthRepository
from backend.app.core.config import get_settings
from backend.app.repositories.investigation_repository import InvestigationRepository
from shared.errors import BugLensError, ErrorCode


def canonical_project_id(value: str) -> str:
    try:
        return str(UUID(value))
    except (ValueError, TypeError, AttributeError) as exc:
        raise BugLensError(ErrorCode.NOT_FOUND, "Project not found.") from exc


def resolve_project_for_create(
    requested_project_id: str | None,
    principal: Principal,
    auth_repository: AuthRepository,
    allowed: set[ProjectRole],
) -> str:
    if not get_settings().auth_enabled:
        return canonical_project_id(requested_project_id or "00000000-0000-0000-0000-000000000001")
    memberships = auth_repository.list_projects(principal.user_id)
    if requested_project_id:
        project_id = canonical_project_id(requested_project_id)
    elif len(memberships) == 1:
        project_id = memberships[0][0].id
    else:
        raise BugLensError(
            ErrorCode.VALIDATION_ERROR,
            "project_id is required when the user has multiple project memberships.",
            details=[{"field": "project_id", "issue": "select an authorized project"}],
        )
    require_project_role(project_id, principal, auth_repository, allowed)
    return project_id


def authorize_investigation(
    investigation_id: str,
    principal: Principal,
    auth_repository: AuthRepository,
    repository: InvestigationRepository,
    allowed: set[ProjectRole] | None = None,
) -> str:
    from backend.app.services.investigation_service import parse_investigation_id

    canonical_id = parse_investigation_id(investigation_id)
    record = repository.get(canonical_id)
    if record is None:
        raise BugLensError(ErrorCode.NOT_FOUND, "Investigation not found.")
    require_project_role(record.project_id, principal, auth_repository, allowed)
    return canonical_id

