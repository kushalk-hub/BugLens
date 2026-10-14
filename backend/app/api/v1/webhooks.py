from fastapi import APIRouter, Request, status

from backend.app.services import webhook_service
from shared.api_contracts.models import WebhookAcceptedResponse

router = APIRouter(tags=["webhooks"])


@router.post(
    "/webhooks/{provider}",
    response_model=WebhookAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def receive_webhook(provider: str, request: Request) -> WebhookAcceptedResponse:
    body = await request.body()
    return webhook_service.handle_provider_webhook(provider, request.headers, body)
