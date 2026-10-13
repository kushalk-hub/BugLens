from fastapi import FastAPI
from fastapi.requests import Request
from fastapi.responses import JSONResponse

from backend.app.api.v1.health import router as health_router
from backend.app.api.v1.investigations import router as investigations_router
from shared.errors import BugLensError


def create_app() -> FastAPI:
    app = FastAPI(
        title="BugLens API",
        version="0.1.0",
    )

    app.include_router(health_router, prefix="/api/v1")
    app.include_router(investigations_router, prefix="/api/v1")

    @app.exception_handler(BugLensError)
    async def handle_buglens_error(_request: Request, error: BugLensError) -> JSONResponse:
        return JSONResponse(
            status_code=error.http_status,
            content=error.to_dict(),
        )

    return app


app = create_app()