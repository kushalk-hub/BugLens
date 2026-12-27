from datetime import UTC, datetime
import time

from fastapi import FastAPI, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.requests import Request
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.responses import Response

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

HTTP_REQUESTS = Counter(
    "buglens_http_requests_total", "HTTP requests", ["method", "route", "status"]
)
HTTP_LATENCY = Histogram(
    "buglens_http_request_duration_seconds", "HTTP request latency", ["method", "route"]
)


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
    # Settings validation also protects direct app construction and startup.
    settings.validate_production_security()
    app = FastAPI(
        title="BugLens API",
        version="0.1.0",
    )

    @app.middleware("http")
    async def record_http_metrics(request: Request, call_next):
        route = request.url.path
        started = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            matched_route = request.scope.get("route")
            route = getattr(matched_route, "path", route)
            HTTP_REQUESTS.labels(request.method, route, str(status_code)).inc()
            HTTP_LATENCY.labels(request.method, route).observe(
                time.perf_counter() - started
            )

    @app.get("/metrics", include_in_schema=False)
    async def prometheus_metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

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
        from backend.app.api.v1.health import _llm_status

        db = "ok" if is_reachable() else "down"
        return HealthResponse(
            status="ok" if db == "ok" else "down",
            components={"database": db, "llm": _llm_status(settings)},
            time=datetime.now(UTC),
        )

    return app


app = create_app()
