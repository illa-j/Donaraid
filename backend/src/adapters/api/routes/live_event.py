from typing import Annotated
from uuid import UUID, uuid7

from fastapi import APIRouter, Depends, Query

from adapters.api.dependencies import (
    get_current_admin,
    get_current_user,
    get_live_event_service,
)
from adapters.api.dependencies.errors import domain_error_to_http
from adapters.api.routes.crud import create_crud_router
from adapters.api.schemas.live_event import (
    LiveEventCreateSchema,
    LiveEventSchema,
    LiveEventUpdateSchema,
)
from domain.entities import LiveEvent, User
from domain.enums import LiveEventStatus, LiveEventType
from domain.exceptions import DomainError
from ports.services import LiveEventServiceInterface


def _build_live_event(payload: LiveEventCreateSchema) -> LiveEvent:
    return LiveEvent(id=uuid7(), **payload.model_dump())


router = create_crud_router(
    prefix="/live-events",
    tag="live-events",
    service_dependency=get_live_event_service,
    create_schema=LiveEventCreateSchema,
    update_schema=LiveEventUpdateSchema,
    read_schema=LiveEventSchema,
    read_dependency=get_current_admin,
    create_dependency=get_current_admin,
    update_dependency=get_current_admin,
    delete_dependency=get_current_admin,
    build_entity=_build_live_event,
)

user_router = APIRouter(prefix="/users/me/live-events", tags=["live-events"])


@user_router.get("", response_model=list[LiveEventSchema])
async def list_my_live_events(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        LiveEventServiceInterface, Depends(get_live_event_service)
    ],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    session_id: UUID | None = Query(default=None),
    event_status: LiveEventStatus | None = Query(
        default=None, alias="status"
    ),
    event_type: LiveEventType | None = Query(default=None),
) -> list[LiveEvent]:
    try:
        return await service.list_for_user(
            current_user.id,
            skip=skip,
            limit=limit,
            session_id=session_id,
            status=event_status,
            event_type=event_type,
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@user_router.get("/count", response_model=int)
async def count_my_live_events(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        LiveEventServiceInterface, Depends(get_live_event_service)
    ],
    session_id: UUID | None = Query(default=None),
    event_status: LiveEventStatus | None = Query(
        default=None, alias="status"
    ),
    event_type: LiveEventType | None = Query(default=None),
) -> int:
    try:
        return await service.count_for_user(
            current_user.id,
            session_id=session_id,
            status=event_status,
            event_type=event_type,
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@user_router.get("/{event_id}", response_model=LiveEventSchema)
async def get_my_live_event(
    event_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        LiveEventServiceInterface, Depends(get_live_event_service)
    ],
) -> LiveEvent:
    try:
        return await service.get_for_user(current_user.id, event_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
