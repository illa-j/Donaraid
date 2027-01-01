from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from adapters.api.dependencies import (
    domain_error_to_http,
    get_current_admin,
    get_current_user,
    get_live_event_service,
)
from adapters.api.routes import create_read_only_crud_router
from adapters.api.schemas.api import LiveEventSchema
from domain.entities import LiveEvent, User
from domain.enums import LiveEventStatus, LiveEventType
from domain.exceptions import DomainError
from ports.services import LiveEventServiceInterface

router = create_read_only_crud_router(
    prefix="/live-events",
    tag="live-events",
    service_dependency=get_live_event_service,
    read_schema=LiveEventSchema,
    read_dependency=get_current_admin,
)

user_router = APIRouter(prefix="/users/me/live-events", tags=["live-events"])


@user_router.get("", response_model=list[LiveEventSchema])
async def list_my_live_events(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[LiveEventServiceInterface, Depends(get_live_event_service)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    overlay_id: Annotated[UUID | None, Query()] = None,
    event_status: Annotated[LiveEventStatus | None, Query(alias="status")] = None,
    event_type: Annotated[LiveEventType | None, Query()] = None,
) -> list[LiveEvent]:
    try:
        return await service.list_for_user(
            current_user.id,
            skip=skip,
            limit=limit,
            overlay_id=overlay_id,
            status=event_status,
            event_type=event_type,
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@user_router.get("/count", response_model=int)
async def count_my_live_events(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[LiveEventServiceInterface, Depends(get_live_event_service)],
    overlay_id: Annotated[UUID | None, Query()] = None,
    event_status: Annotated[LiveEventStatus | None, Query(alias="status")] = None,
    event_type: Annotated[LiveEventType | None, Query()] = None,
) -> int:
    try:
        return await service.count_for_user(
            current_user.id,
            overlay_id=overlay_id,
            status=event_status,
            event_type=event_type,
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@user_router.get("/{event_id}", response_model=LiveEventSchema)
async def get_my_live_event(
    event_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[LiveEventServiceInterface, Depends(get_live_event_service)],
) -> LiveEvent:
    try:
        return await service.get_for_user(current_user.id, event_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
