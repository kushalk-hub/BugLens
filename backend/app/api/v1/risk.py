"""Release risk assessment endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from backend.app.dependencies.providers import get_repository_dependency
from backend.app.repositories.investigation_repository import InvestigationRepository
from backend.app.services import risk_service
from backend.app.services.investigation_service import parse_investigation_id, _require_record
from shared.api_contracts.models import InvestigationListItem

router = APIRouter()


def _record_to_dict(record, repository: InvestigationRepository) -> dict:
    test_runs = [tr.model_dump(mode="json") for tr in repository.get_test_runs(record.id)]
    limitations = repository.get_limitations(record.id)
    status = record.status.value if hasattr(record.status, "value") else str(record.status)
    verification = record.verification_status.value if hasattr(record.verification_status, "value") else (str(record.verification_status) if record.verification_status else None)
    return {
        "id": record.id,
        "title": record.title,
        "status": status,
        "verification_status": verification,
        "test_runs": test_runs,
        "limitations": limitations,
    }


@router.get("/risk/project")
def project_risk(
    project_id: str | None = Query(default=None),
    repository: InvestigationRepository = Depends(get_repository_dependency),
) -> dict:
    """Transparent rule-based release-risk summary computed from real investigation records."""
    records = repository.list_records(project_id=project_id)
    dicts = [_record_to_dict(r, repository) for r in records]
    return risk_service.compute_project_risk(dicts, project_id=project_id)


@router.get("/risk/investigations/{investigation_id}")
def investigation_risk(
    investigation_id: str,
    repository: InvestigationRepository = Depends(get_repository_dependency),
) -> dict:
    """Transparent rule-based risk assessment for one investigation."""
    canonical = parse_investigation_id(investigation_id)
    record = _require_record(canonical, repository)
    data = _record_to_dict(record, repository)
    assessment = risk_service.compute_investigation_risk(data)
    status = record.status.value if hasattr(record.status, "value") else str(record.status)
    verification = record.verification_status.value if hasattr(record.verification_status, "value") else (str(record.verification_status) if record.verification_status else None)
    return {
        "investigation_id": canonical,
        "title": record.title,
        "status": status,
        "verification_status": verification,
        **assessment,
        "generated_at": risk_service._now().isoformat(),
    }
