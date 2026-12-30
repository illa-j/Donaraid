from uuid import UUID, uuid7

from adapters.api.dependencies import get_current_admin, get_live_channel_service
from adapters.api.routes import create_crud_router, create_user_crud_router
from adapters.schemas.api import (
    LiveChannelCreateSchema,
    LiveChannelSchema,
    LiveChannelUpdateSchema,
    UserLiveChannelCreateSchema,
    UserLiveChannelUpdateSchema,
)
from domain.entities import LiveChannel


def _build_live_channel(payload: LiveChannelCreateSchema) -> LiveChannel:
    return LiveChannel(id=uuid7(), **payload.model_dump())


def _build_user_live_channel(
    payload: UserLiveChannelCreateSchema, user_id: UUID
) -> LiveChannel:
    return LiveChannel(id=uuid7(), user_id=user_id, **payload.model_dump())


router = create_crud_router(
    prefix="/live-channels",
    tag="live-channels",
    service_dependency=get_live_channel_service,
    create_schema=LiveChannelCreateSchema,
    update_schema=LiveChannelUpdateSchema,
    read_schema=LiveChannelSchema,
    read_dependency=get_current_admin,
    create_dependency=get_current_admin,
    update_dependency=get_current_admin,
    delete_dependency=get_current_admin,
    build_entity=_build_live_channel,
)

user_router = create_user_crud_router(
    prefix="/users/me/live-channels",
    tag="live-channels",
    service_dependency=get_live_channel_service,
    create_schema=UserLiveChannelCreateSchema,
    update_schema=UserLiveChannelUpdateSchema,
    read_schema=LiveChannelSchema,
    build_entity=_build_user_live_channel,
)
