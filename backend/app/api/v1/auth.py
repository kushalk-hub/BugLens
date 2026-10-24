from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Request, Response

from backend.app.auth.dependencies import get_current_principal, require_csrf
from backend.app.auth.models import LEGACY_PROJECT_ID, Principal, ProjectRole, SessionRecord
from backend.app.auth.repository import AuthRepository
from backend.app.auth.schemas import (
    AuthSessionResponse,
    AuthUserResponse,
    LoginRequest,
    ProjectAccessResponse,
    UserCreateRequest,
)
from backend.app.auth.security import hash_password, hash_secret, new_secret, verify_password
from backend.app.core.config import get_settings
from backend.app.dependencies.providers import get_auth_repository_dependency
from shared.errors import BugLensError, ErrorCode

router = APIRouter(prefix="/auth", tags=["authentication"])

# The dummy hash keeps an unknown email from taking a much faster path than a bad password.
_DUMMY_HASH = hash_password("buglens-invalid-login-timing-value")


def _session_response(
    user, csrf_token: str, auth_repository: AuthRepository
) -> AuthSessionResponse:
    projects = [
        ProjectAccessResponse(id=p.id, name=p.name, slug=p.slug, role=role)
        for p, role in auth_repository.list_projects(user.id)
    ]
    return AuthSessionResponse(
        user=AuthUserResponse(id=user.id, email=user.email, display_name=user.display_name),
        csrf_token=csrf_token,
        projects=projects,
    )


@router.post("/login", response_model=AuthSessionResponse)
def login(
    request: LoginRequest,
    response: Response,
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> AuthSessionResponse:
    user = auth_repository.get_user_by_email(str(request.email))
    encoded = user.password_hash if user else _DUMMY_HASH
    valid = verify_password(request.password, encoded)
    if not user or not user.active or not valid:
        raise BugLensError(ErrorCode.UNAUTHORIZED, "Invalid email or password.")

    raw_session = new_secret()
    csrf_token = new_secret()
    settings = get_settings()
    expires_at = datetime.now(UTC) + timedelta(seconds=settings.auth_session_ttl_seconds)
    auth_repository.create_session(
        SessionRecord(
            id=str(uuid4()),
            user_id=user.id,
            token_hash=hash_secret(raw_session),
            csrf_hash=hash_secret(csrf_token),
            expires_at=expires_at,
        )
    )
    response.set_cookie(
        key=settings.auth_cookie_name,
        value=raw_session,
        max_age=settings.auth_session_ttl_seconds,
        httponly=True,
        secure=settings.secure_auth_cookie(),
        samesite=settings.auth_cookie_samesite,
        path="/",
    )
    response.set_cookie(
        key=f"{settings.auth_cookie_name}_csrf",
        value=csrf_token,
        max_age=settings.auth_session_ttl_seconds,
        httponly=False,
        secure=settings.secure_auth_cookie(),
        samesite=settings.auth_cookie_samesite,
        path="/",
    )
    return _session_response(user, csrf_token, auth_repository)


@router.get("/me", response_model=AuthSessionResponse)
def current_user(
    request: Request,
    principal: Annotated[Principal, Depends(get_current_principal)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> AuthSessionResponse:
    user = auth_repository.get_user(principal.user_id)
    if user is None or not user.active:
        raise BugLensError(ErrorCode.UNAUTHORIZED, "User is unavailable.")
    csrf_token = request.cookies.get(f"{get_settings().auth_cookie_name}_csrf", "")
    if not csrf_token or not secrets.compare_digest(hash_secret(csrf_token), principal.csrf_hash):
        raise BugLensError(
            ErrorCode.UNAUTHORIZED, "A valid CSRF token is required.", http_status=403
        )
    return _session_response(user, csrf_token, auth_repository)


@router.post("/users", response_model=AuthUserResponse, status_code=201)
def create_user(
    request: UserCreateRequest,
    principal: Annotated[Principal, Depends(require_csrf)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> AuthUserResponse:
    if auth_repository.get_role(LEGACY_PROJECT_ID, principal.user_id) is not ProjectRole.ADMIN:
        raise BugLensError(
            ErrorCode.UNAUTHORIZED, "A system administrator is required.", http_status=403
        )
    try:
        user = auth_repository.create_user(
            str(request.email), request.display_name, hash_password(request.initial_password)
        )
    except ValueError as exc:
        raise BugLensError(ErrorCode.CONFLICT, "A user with this email already exists.") from exc
    return AuthUserResponse(id=user.id, email=user.email, display_name=user.display_name)


@router.post("/logout", status_code=204)
def logout(
    response: Response,
    principal: Annotated[Principal, Depends(require_csrf)],
    auth_repository: Annotated[AuthRepository, Depends(get_auth_repository_dependency)],
) -> Response:
    auth_repository.revoke_session(principal.session_token_hash)
    response.delete_cookie(
        key=get_settings().auth_cookie_name,
        path="/",
        httponly=True,
        secure=get_settings().secure_auth_cookie(),
        samesite=get_settings().auth_cookie_samesite,
    )
    response.delete_cookie(
        key=f"{get_settings().auth_cookie_name}_csrf",
        path="/",
        secure=get_settings().secure_auth_cookie(),
        samesite=get_settings().auth_cookie_samesite,
    )
    # The route declares 204, but the injected Response still carries the
    # default 200. Set it explicitly: returning the injected response as-is
    # leaves the status undefined for some ASGI test clients.
    response.status_code = 204
    return response

