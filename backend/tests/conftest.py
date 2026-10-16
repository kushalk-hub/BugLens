import pytest
from fastapi.testclient import TestClient

from backend.app.dependencies.providers import get_repository_dependency
from backend.app.main import app
from backend.app.repositories.investigation_repository import InMemoryInvestigationRepository
from shared.api_contracts.models import RetrievalDiagnostics


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def repository(monkeypatch):
    """Run every backend test hermetically: in-memory storage, no retrieval I/O."""

    in_memory = InMemoryInvestigationRepository()
    app.dependency_overrides[get_repository_dependency] = lambda: in_memory
    monkeypatch.setattr(
        "backend.app.services.evidence_service.search_evidence",
        lambda *_args, **_kwargs: ([], RetrievalDiagnostics()),
    )
    yield in_memory
    app.dependency_overrides.pop(get_repository_dependency, None)
