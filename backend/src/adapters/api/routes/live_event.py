from uuid import uuid7

from adapters.api.dependencies import get_current_admin, get_live_event_service
from adapters.api.routes.crud import create_crud_router
from adapters.api.schemas.live_event import (
    LiveEventCreateSchema,
    LiveEventSchema,
    LiveEventUpdateSchema,
)
from domain.entities import LiveEvent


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
