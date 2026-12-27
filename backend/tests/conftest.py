import pytest
from fastapi.testclient import TestClient

from backend.app.auth.dependencies import get_current_principal, require_csrf
from backend.app.core.config import get_settings
from backend.app.auth.models import LEGACY_PROJECT_ID, Principal, ProjectRecord, ProjectRole
from backend.app.auth.repository import InMemoryAuthRepository
from backend.app.auth.security import hash_password
from backend.app.dependencies.providers import (
    get_auth_repository_dependency,
    get_repository_dependency,
)
from backend.app.main import app
from backend.app.repositories.investigation_repository import InMemoryInvestigationRepository
from shared.api_contracts.models import RetrievalDiagnostics


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth_client(monkeypatch, repository, auth_repository):
    """A client that exercises the real cookie/session dependencies."""
    from backend.app.main import create_app

    monkeypatch.setenv("AUTH_ENABLED", "true")
    get_settings.cache_clear()
    auth_app = create_app()
    auth_app.dependency_overrides[get_repository_dependency] = lambda: repository
    auth_app.dependency_overrides[get_auth_repository_dependency] = lambda: auth_repository
    try:
        with TestClient(auth_app) as test_client:
            yield test_client
    finally:
        get_settings.cache_clear()


@pytest.fixture(autouse=True)
def unconfigured_llm(monkeypatch):
    """Keep the suite hermetic: a developer's ``.env`` must not change results.

    ``.env`` is not committed, so a machine with a real ``OPENROUTER_API_KEY``
    would otherwise make these tests assert against a configured LLM. Environment
    variables outrank the ``.env`` file in pydantic-settings, so overriding them
    here is enough; ``get_settings`` is cached, so the cache is cleared around
    each test.
    """

    monkeypatch.setenv("LLM_PROVIDER", "heuristic")
    monkeypatch.setenv("OPENROUTER_API_KEY", "")
    monkeypatch.setenv("GPT2_MODEL_PATH", "")
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def repository(monkeypatch, auth_repository):
    """Run every backend test hermetically: in-memory storage, no retrieval I/O."""

    in_memory = InMemoryInvestigationRepository()
    user = auth_repository.create_user(
        "test-admin@example.com", "Test Admin", hash_password("test-password-long-enough")
    )
    auth_repository.add_member(LEGACY_PROJECT_ID, user.id, ProjectRole.ADMIN)
    principal = Principal(
        user_id=user.id,
        email=user.email,
        display_name=user.display_name,
        session_id="test-session",
        session_token_hash="test-token-hash",
        csrf_hash="test-csrf-hash",
    )
    app.dependency_overrides[get_repository_dependency] = lambda: in_memory
    app.dependency_overrides[get_auth_repository_dependency] = lambda: auth_repository
    app.dependency_overrides[get_current_principal] = lambda: principal
    app.dependency_overrides[require_csrf] = lambda: principal
    monkeypatch.delenv("SAMPLE_REPO_PATH", raising=False)
    monkeypatch.setattr(
        "backend.app.services.evidence_service.search_evidence",
        lambda *_args, **_kwargs: ([], RetrievalDiagnostics()),
    )
    yield in_memory
    app.dependency_overrides.pop(get_repository_dependency, None)
    app.dependency_overrides.pop(get_auth_repository_dependency, None)
    app.dependency_overrides.pop(get_current_principal, None)
    app.dependency_overrides.pop(require_csrf, None)


@pytest.fixture()
def auth_repository():
    auth_repository = InMemoryAuthRepository()
    auth_repository.projects[LEGACY_PROJECT_ID] = ProjectRecord(
        LEGACY_PROJECT_ID, "Legacy BugLens Project", "legacy"
    )
    return auth_repository
