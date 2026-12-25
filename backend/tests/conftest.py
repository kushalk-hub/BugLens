import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import get_settings
from backend.app.dependencies.providers import get_repository_dependency
from backend.app.main import app
from backend.app.repositories.investigation_repository import InMemoryInvestigationRepository
from shared.api_contracts.models import RetrievalDiagnostics


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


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
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def repository(monkeypatch):
    """Run every backend test hermetically: in-memory storage, no retrieval I/O,
    no sample-repo test execution (SAMPLE_REPO_PATH must not leak in)."""

    in_memory = InMemoryInvestigationRepository()
    app.dependency_overrides[get_repository_dependency] = lambda: in_memory
    monkeypatch.setattr(
        "backend.app.services.evidence_service.search_evidence",
        lambda *_args, **_kwargs: ([], RetrievalDiagnostics()),
    )
    monkeypatch.delenv("SAMPLE_REPO_PATH", raising=False)
    yield in_memory
    app.dependency_overrides.pop(get_repository_dependency, None)
