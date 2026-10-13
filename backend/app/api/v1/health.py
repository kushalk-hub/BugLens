from datetime import datetime, timezone

from fastapi import APIRouter

from shared.api_contracts.models import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    return HealthResponse(
        components={"api": "ok"},
        time=datetime.now(timezone.utc),
    )