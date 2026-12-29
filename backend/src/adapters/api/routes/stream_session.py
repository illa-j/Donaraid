from uuid import UUID, uuid7

from adapters.api.dependencies import get_current_admin, get_stream_session_service
from adapters.api.routes.crud import create_crud_router, create_user_crud_router
from adapters.api.schemas.stream_session import (
    StreamSessionCreateSchema,
    StreamSessionSchema,
    StreamSessionUpdateSchema,
    UserStreamSessionCreateSchema,
)
from domain.entities import StreamSession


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
