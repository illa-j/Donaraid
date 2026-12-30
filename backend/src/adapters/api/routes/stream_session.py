from typing import Annotated
from uuid import UUID, uuid7

from fastapi import Depends, Query

from adapters.api.dependencies import (
    get_current_admin,
    get_current_user,
    get_live_event_service,
    get_stream_session_service,
)
from adapters.api.dependencies.errors import domain_error_to_http
from adapters.api.routes.crud import create_crud_router, create_user_crud_router
from adapters.api.schemas.live_event import LiveEventSchema
from adapters.api.schemas.stream_session import (
    StreamSessionCreateSchema,
    StreamSessionSchema,
    StreamSessionUpdateSchema,
    UserStreamSessionCreateSchema,
)
from domain.entities import LiveEvent, StreamSession, User
from domain.exceptions import DomainError
from ports.services import LiveEventServiceInterface, StreamSessionServiceInterface


def _build_stream_session(payload: StreamSessionCreateSchema) -> StreamSession:
    return StreamSession(id=uuid7(), **payload.model_dump())


def _build_user_stream_session(
    payload: UserStreamSessionCreateSchema, user_id: UUID
) -> StreamSession:
    return StreamSession(id=uuid7(), user_id=user_id, **payload.model_dump())


router = create_crud_router(
    prefix="/stream-sessions",
    tag="stream-sessions",
    service_dependency=get_stream_session_service,
    create_schema=StreamSessionCreateSchema,
    update_schema=StreamSessionUpdateSchema,
    read_schema=StreamSessionSchema,
    read_dependency=get_current_admin,
    create_dependency=get_current_admin,
    update_dependency=get_current_admin,
    delete_dependency=get_current_admin,
    build_entity=_build_stream_session,
)

user_router = create_user_crud_router(
    prefix="/users/me/stream-sessions",
    tag="stream-sessions",
    service_dependency=get_stream_session_service,
    create_schema=UserStreamSessionCreateSchema,
    update_schema=StreamSessionUpdateSchema,
    read_schema=StreamSessionSchema,
    build_entity=_build_user_stream_session,
)


@user_router.get("/{session_id}/events", response_model=list[LiveEventSchema])
async def list_my_session_events(
    session_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session_service: Annotated[
        StreamSessionServiceInterface, Depends(get_stream_session_service)
    ],
    event_service: Annotated[
        LiveEventServiceInterface, Depends(get_live_event_service)
    ],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[LiveEvent]:
    try:
        await session_service.get_for_user(current_user.id, session_id)
        return await event_service.list_for_user(
            current_user.id,
            skip=skip,
            limit=limit,
            session_id=session_id,
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
