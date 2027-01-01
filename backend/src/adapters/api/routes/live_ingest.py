from typing import Annotated

from fastapi import APIRouter, Depends, Header, status

from adapters.api.dependencies import (
    domain_error_to_http,
    get_live_event_service,
)
from adapters.api.schemas.api import (
    LiveEventIngestResponseSchema,
    LiveEventIngestSchema,
)
from domain.exceptions import DomainError
from ports.services import LiveEventServiceInterface

router = APIRouter(prefix="/live", tags=["live"])


@router.post(
    "/ingest",
    response_model=LiveEventIngestResponseSchema,
    status_code=status.HTTP_202_ACCEPTED,
)
async def ingest_live_event(
    payload: LiveEventIngestSchema,
    ingest_token: Annotated[str, Header(alias="X-Ingest-Token", min_length=1)],
    service: Annotated[LiveEventServiceInterface, Depends(get_live_event_service)],
) -> LiveEventIngestResponseSchema:
    try:
        result = await service.ingest(ingest_token, payload.to_incoming())
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return LiveEventIngestResponseSchema.from_result(result)
