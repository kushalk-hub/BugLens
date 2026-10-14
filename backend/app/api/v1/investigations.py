from fastapi import APIRouter, status

from backend.app.services.investigation_service import (
    create_investigation as store_investigation,
)
from backend.app.services.investigation_service import (
    get_investigation_report,
)
from shared.api_contracts.models import (
    InvestigationCreateRequest,
    InvestigationSummary,
    ReportResponse,
)

router = APIRouter(tags=["investigations"])


@router.post(
    "/investigations",
    response_model=InvestigationSummary,
    status_code=status.HTTP_201_CREATED,
)
def create_investigation(
    request: InvestigationCreateRequest,
) -> InvestigationSummary:
    return store_investigation(request)


@router.get(
    "/investigations/{investigation_id}/report",
    response_model=ReportResponse,
)
def get_report(investigation_id: str) -> ReportResponse:
    return get_investigation_report(investigation_id)
