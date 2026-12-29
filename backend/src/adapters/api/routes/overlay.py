import secrets
from typing import Annotated
from uuid import UUID, uuid7

from fastapi import Depends

from adapters.api.dependencies import (
    get_current_admin,
    get_current_user,
    get_overlay_service,
)
from adapters.api.dependencies.errors import domain_error_to_http
from adapters.api.routes.crud import create_crud_router, create_user_crud_router
from adapters.api.schemas.overlay import (
    OverlayCreateSchema,
    OverlaySchema,
    OverlayUpdateSchema,
    UserOverlayCreateSchema,
)
from domain.entities import Overlay, User
from domain.exceptions import DomainError
from ports.services import OverlayServiceInterface


def _build_overlay(payload: OverlayCreateSchema) -> Overlay:
    data = payload.model_dump()
    token = data.pop("token") or secrets.token_urlsafe(32)
    return Overlay(id=uuid7(), token=token, **data)


def _build_user_overlay(
    payload: UserOverlayCreateSchema, user_id: UUID
) -> Overlay:
    data = payload.model_dump()
    token = data.pop("token") or secrets.token_urlsafe(32)
    return Overlay(id=uuid7(), user_id=user_id, token=token, **data)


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
    build_entity=_build_overlay,
)

user_router = create_user_crud_router(
    prefix="/users/me/overlays",
    tag="overlays",
    service_dependency=get_overlay_service,
    create_schema=UserOverlayCreateSchema,
    update_schema=OverlayUpdateSchema,
    read_schema=OverlaySchema,
    build_entity=_build_user_overlay,
)


@user_router.post("/{overlay_id}/rotate-token", response_model=OverlaySchema)
async def rotate_overlay_token(
    overlay_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        OverlayServiceInterface, Depends(get_overlay_service)
    ],
) -> Overlay:
    try:
        return await service.update_for_user(
            current_user.id,
            overlay_id,
            token=secrets.token_urlsafe(32),
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
