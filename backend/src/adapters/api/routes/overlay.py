import secrets
from typing import Annotated
from uuid import UUID

from fastapi import Depends, status

from adapters.api.dependencies import (
    domain_error_to_http,
    get_current_admin,
    get_current_user,
    get_live_event_service,
    get_overlay_service,
)
from adapters.api.routes import create_crud_router, create_user_crud_router
from adapters.api.schemas.api import (
    LiveEventIngestResponseSchema,
    LiveEventIngestSchema,
    OverlayCreateSchema,
    OverlaySchema,
    OverlayUpdateSchema,
    UserOverlayCreateSchema,
    UserOverlayUpdateSchema,
)
from adapters.api.schemas.mappers import build_overlay, build_user_overlay
from domain.entities import Overlay, User
from domain.exceptions import DomainError
from ports.services import LiveEventServiceInterface, OverlayServiceInterface

router = create_crud_router(
    prefix="/overlays",
    tag="overlays",
    service_dependency=get_overlay_service,
    create_schema=OverlayCreateSchema,
    update_schema=OverlayUpdateSchema,
    read_schema=OverlaySchema,
    read_dependency=get_current_admin,
    create_dependency=get_current_admin,
    update_dependency=get_current_admin,
    delete_dependency=get_current_admin,
    build_entity=build_overlay,
)

user_router = create_user_crud_router(
    prefix="/users/me/overlays",
    tag="overlays",
    service_dependency=get_overlay_service,
    create_schema=UserOverlayCreateSchema,
    update_schema=UserOverlayUpdateSchema,
    read_schema=OverlaySchema,
    build_entity=build_user_overlay,
)


@user_router.post("/{overlay_id}/rotate-token", response_model=OverlaySchema)
async def rotate_overlay_token(
    overlay_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[OverlayServiceInterface, Depends(get_overlay_service)],
) -> Overlay:
    try:
        return await service.update_for_user(
            current_user.id,
            overlay_id,
            token=secrets.token_urlsafe(32),
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@user_router.post("/{overlay_id}/rotate-ingest-token", response_model=OverlaySchema)
async def rotate_ingest_token(
    overlay_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[OverlayServiceInterface, Depends(get_overlay_service)],
) -> Overlay:
    try:
        return await service.rotate_ingest_token(current_user.id, overlay_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@user_router.post(
    "/{overlay_id}/test-event",
    response_model=LiveEventIngestResponseSchema,
    status_code=status.HTTP_202_ACCEPTED,
)
async def send_test_overlay_event(
    overlay_id: UUID,
    payload: LiveEventIngestSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[LiveEventServiceInterface, Depends(get_live_event_service)],
) -> LiveEventIngestResponseSchema:
    try:
        result = await service.ingest_for_overlay(
            current_user.id, overlay_id, payload.to_incoming()
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return LiveEventIngestResponseSchema.from_result(result)
