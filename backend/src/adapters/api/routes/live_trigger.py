from adapters.api.dependencies import get_current_admin, get_live_trigger_service
from adapters.api.routes import create_crud_router, create_user_crud_router
from adapters.api.schemas.api import (
    LiveTriggerCreateSchema,
    LiveTriggerSchema,
    LiveTriggerUpdateSchema,
    UserLiveTriggerCreateSchema,
    UserLiveTriggerUpdateSchema,
)
from adapters.api.schemas.mappers import build_live_trigger, build_user_live_trigger

router = create_crud_router(
    prefix="/live-triggers",
    tag="live-triggers",
    service_dependency=get_live_trigger_service,
    create_schema=LiveTriggerCreateSchema,
    update_schema=LiveTriggerUpdateSchema,
    read_schema=LiveTriggerSchema,
    read_dependency=get_current_admin,
    create_dependency=get_current_admin,
    update_dependency=get_current_admin,
    delete_dependency=get_current_admin,
    build_entity=build_live_trigger,
)

user_router = create_user_crud_router(
    prefix="/users/me/live-triggers",
    tag="live-triggers",
    service_dependency=get_live_trigger_service,
    create_schema=UserLiveTriggerCreateSchema,
    update_schema=UserLiveTriggerUpdateSchema,
    read_schema=LiveTriggerSchema,
    build_entity=build_user_live_trigger,
)
