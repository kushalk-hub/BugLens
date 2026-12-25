from datetime import UTC, datetime

from fastapi import FastAPI, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.requests import Request
from fastapi.responses import JSONResponse

from backend.app.api.v1.crash_testing import router as crash_testing_router
from backend.app.api.v1.duplicates import router as duplicates_router
from backend.app.api.v1.health import router as health_router
from backend.app.api.v1.investigations import router as investigations_router
from backend.app.api.v1.metrics import router as metrics_router
from backend.app.api.v1.observability import router as observability_router
from backend.app.api.v1.projects import router as projects_router
from backend.app.api.v1.risk import router as risk_router
from backend.app.api.v1.search import router as search_router
from backend.app.api.v1.webhooks import router as webhook_router
from backend.app.core.config import get_settings
from backend.app.core.database import is_reachable
from shared.api_contracts.models import ErrorDetail, ErrorEnvelope, ErrorResponse, HealthResponse
from shared.errors import BugLensError, ErrorCode


def _validation_error_envelope(exc: RequestValidationError) -> dict:
    """Translate a pydantic/FastAPI validation error into the shared envelope."""

    details = []
    for error in exc.errors():
        location = error.get("loc", ())
        field = ".".join(str(part) for part in location if part not in ("body", "path", "query"))
        details.append(
            ErrorDetail(field=field or None, issue=str(error.get("msg", "invalid value")))
        )
    return ErrorEnvelope(
        error=ErrorResponse(
            code=ErrorCode.VALIDATION_ERROR.value,
            message="Request validation failed.",
            details=details,
        )
    ).model_dump()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="BugLens API",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins(),
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-CSRF-Token"],
        allow_credentials=True,
    )

    routers = [
        health_router,
        investigations_router,
        metrics_router,
        projects_router,
        search_router,
        duplicates_router,
        observability_router,
        risk_router,
        crash_testing_router,
        webhook_router,
    ]
    if settings.auth_enabled:
        from backend.app.api.v1.auth import router as auth_router

        routers.append(auth_router)
    for router in routers:
        app.include_router(router, prefix=settings.api_v1_prefix)

    @app.exception_handler(BugLensError)
    async def handle_buglens_error(_request: Request, error: BugLensError) -> JSONResponse:
        return JSONResponse(
            status_code=error.http_status,
            content=error.to_dict(),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation(
        _request: Request, error: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=_validation_error_envelope(error),
        )

    @app.get("/health", include_in_schema=False)
    async def root_health():
        db = "ok" if is_reachable() else "down"
        return HealthResponse(
            status="ok" if db == "ok" else "down",
            components={"database": db, "llm": "unconfigured"},
            time=datetime.now(UTC),
        )

    return app


app = create_app()
