import threading
import time
from collections import defaultdict, deque

from fastapi import APIRouter, HTTPException, Request, status

from backend.app.services import webhook_service
from shared.api_contracts.models import WebhookAcceptedResponse

router = APIRouter(tags=["webhooks"])
_RATE_LOCK = threading.Lock()
_REQUESTS: dict[str, deque[float]] = defaultdict(deque)
_MAX_BODY_BYTES = 1_048_576
_RATE_WINDOW_SECONDS = 60
_RATE_LIMIT = 60


def _enforce_rate_limit(client_key: str) -> None:
    now = time.monotonic()
    with _RATE_LOCK:
        recent = _REQUESTS[client_key]
        while recent and now - recent[0] >= _RATE_WINDOW_SECONDS:
            recent.popleft()
        if len(recent) >= _RATE_LIMIT:
            raise HTTPException(status_code=429, detail="Webhook rate limit exceeded.")
        recent.append(now)


@router.post(
    "/webhooks/{provider}",
    response_model=WebhookAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def receive_webhook(provider: str, request: Request) -> WebhookAcceptedResponse:
    _enforce_rate_limit(request.client.host if request.client else "unknown")
    length = request.headers.get("content-length")
    if length:
        try:
            if int(length) > _MAX_BODY_BYTES:
                raise HTTPException(status_code=413, detail="Webhook body is too large.")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid content length.") from exc
    chunks: list[bytes] = []
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > _MAX_BODY_BYTES:
            raise HTTPException(status_code=413, detail="Webhook body is too large.")
        chunks.append(chunk)
    body = b"".join(chunks)
    return webhook_service.handle_provider_webhook(provider, request.headers, body)
