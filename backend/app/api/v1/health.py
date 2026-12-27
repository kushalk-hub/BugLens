from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from backend.app.core.config import Settings
from backend.app.core.database import is_reachable
from backend.app.dependencies.providers import get_settings_dependency
from shared.api_contracts.models import HealthResponse

router = APIRouter(tags=["health"])


def _llm_status(settings: Settings) -> str:
    provider = (settings.llm_provider or "").strip().lower()
    if provider in {"local", "gpt2", "local_gpt2"}:
        from pathlib import Path

        model_path = (settings.gpt2_model_path or "").strip()
        return "configured" if model_path and Path(model_path).is_dir() else "unconfigured"
    return "unconfigured"


@router.get("/health", response_model=HealthResponse)
def get_health(
    settings: Annotated[Settings, Depends(get_settings_dependency)],
) -> HealthResponse | JSONResponse:
    database = "ok" if is_reachable() else "down"
    response = HealthResponse(
        status="ok" if database == "ok" else "down",
        components={"database": database, "llm": _llm_status(settings)},
        time=datetime.now(UTC),
    )
    if database != "ok":
        return JSONResponse(status_code=503, content=response.model_dump(mode="json"))
    return response
