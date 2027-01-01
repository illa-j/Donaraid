from adapters.api.dependencies import get_current_admin, get_live_channel_service
from adapters.api.routes import create_crud_router, create_user_crud_router
from adapters.api.schemas.api import (
    LiveChannelCreateSchema,
    LiveChannelSchema,
    LiveChannelUpdateSchema,
    UserLiveChannelCreateSchema,
    UserLiveChannelUpdateSchema,
)
from adapters.api.schemas.mappers import build_live_channel, build_user_live_channel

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
    build_entity=build_live_channel,
)

user_router = create_user_crud_router(
    prefix="/users/me/live-channels",
    tag="live-channels",
    service_dependency=get_live_channel_service,
    create_schema=UserLiveChannelCreateSchema,
    update_schema=UserLiveChannelUpdateSchema,
    read_schema=LiveChannelSchema,
    build_entity=build_user_live_channel,
)
