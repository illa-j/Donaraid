from uuid import UUID, uuid7

from adapters.api.dependencies import get_current_admin, get_live_trigger_service
from adapters.api.routes import create_crud_router, create_user_crud_router
from adapters.schemas.api import (
    LiveTriggerCreateSchema,
    LiveTriggerSchema,
    LiveTriggerUpdateSchema,
    UserLiveTriggerCreateSchema,
    UserLiveTriggerUpdateSchema,
)
from domain.entities import LiveTrigger


def _build_live_trigger(payload: LiveTriggerCreateSchema) -> LiveTrigger:
    return LiveTrigger(id=uuid7(), **payload.model_dump())


def _build_user_live_trigger(
    payload: UserLiveTriggerCreateSchema, user_id: UUID
) -> LiveTrigger:
    return LiveTrigger(id=uuid7(), user_id=user_id, **payload.model_dump())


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
    build_entity=_build_live_trigger,
)

user_router = create_user_crud_router(
    prefix="/users/me/live-triggers",
    tag="live-triggers",
    service_dependency=get_live_trigger_service,
    create_schema=UserLiveTriggerCreateSchema,
    update_schema=UserLiveTriggerUpdateSchema,
    read_schema=LiveTriggerSchema,
    build_entity=_build_user_live_trigger,
)
