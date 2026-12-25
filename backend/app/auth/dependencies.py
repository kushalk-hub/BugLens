from __future__ import annotations

import secrets
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, Request

from backend.app.auth.models import Principal, ProjectRole
from backend.app.auth.repository import AuthRepository
from backend.app.auth.security import hash_secret
from backend.app.core.config import get_settings
from backend.app.dependencies.providers import get_auth_repository_dependency
from shared.errors import BugLensError, ErrorCode


def get_current_principal(
    request: Request,
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> Principal:
    if not get_settings().auth_enabled:
        return Principal(
            user_id="buglens-demo-user",
            email="demo@buglens.local",
            display_name="Demo User",
            session_id="demo-session",
            session_token_hash="",
            csrf_hash="",
        )
    cookie_name = get_settings().auth_cookie_name
    raw_token = request.cookies.get(cookie_name)
    if not raw_token:
        raise BugLensError(ErrorCode.UNAUTHORIZED, "Authentication is required.")
    token_hash = hash_secret(raw_token)
    found = auth_repository.get_session(token_hash)
    if not found:
        raise BugLensError(ErrorCode.UNAUTHORIZED, "Session is invalid or expired.")
    session, user = found
    now = datetime.now(UTC)
    if session.revoked_at is not None or session.expires_at <= now or not user.active:
        raise BugLensError(ErrorCode.UNAUTHORIZED, "Session is invalid or expired.")
    return Principal(
        user_id=user.id,
        email=user.email,
        display_name=user.display_name,
        session_id=session.id,
        session_token_hash=token_hash,
        csrf_hash=session.csrf_hash,
    )


def require_csrf(
    request: Request,
    principal: Annotated[Principal, Depends(get_current_principal)],
) -> Principal:
    if not get_settings().auth_enabled:
        return principal
    supplied = request.headers.get("X-CSRF-Token", "")
    if not supplied or not secrets.compare_digest(hash_secret(supplied), principal.csrf_hash):
        raise BugLensError(
            ErrorCode.UNAUTHORIZED, "A valid CSRF token is required.", http_status=403
        )
    return principal


def require_project_role(
    project_id: str,
    principal: Principal,
    auth_repository: AuthRepository,
    allowed: set[ProjectRole] | None = None,
) -> ProjectRole:
    if not get_settings().auth_enabled:
        return ProjectRole.ADMIN
    role = auth_repository.get_role(project_id, principal.user_id)
    if role is None:
        raise BugLensError(ErrorCode.NOT_FOUND, "Project not found.")
    if allowed and role not in allowed and role is not ProjectRole.ADMIN:
        raise BugLensError(
            ErrorCode.UNAUTHORIZED,
            "Your project role cannot perform this action.",
            http_status=403,
        )
    return role

