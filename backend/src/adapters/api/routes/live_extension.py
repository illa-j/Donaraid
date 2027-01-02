from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from adapters.api.dependencies import (
    domain_error_to_http,
    get_current_user,
    get_live_extension_service,
)
from adapters.api.schemas.api import (
    LiveExtensionCatalogItemSchema,
    LiveExtensionConnectionSchema,
    LiveExtensionPairingCodeCreateSchema,
    LiveExtensionPairingCodeSchema,
    LiveExtensionPairRequestSchema,
    LiveExtensionPairSchema,
)
from domain.constants import TIKTOK_LIVE_EXTENSION_CATALOG
from domain.entities import User
from domain.exceptions import DomainError
from ports.services import LiveExtensionServiceInterface

public_router = APIRouter(prefix="/live/extension", tags=["live-extension"])
user_router = APIRouter(prefix="/users/me/live-extensions", tags=["live-extension"])


def _catalog() -> list[LiveExtensionCatalogItemSchema]:
    return [
        LiveExtensionCatalogItemSchema.from_item(item)
        for item in TIKTOK_LIVE_EXTENSION_CATALOG
    ]


@public_router.get(
    "/catalog",
    response_model=list[LiveExtensionCatalogItemSchema],
)
async def get_live_extension_catalog() -> list[LiveExtensionCatalogItemSchema]:
    return _catalog()


@public_router.post(
    "/pair",
    response_model=LiveExtensionPairSchema,
)
async def pair_live_extension(
    payload: LiveExtensionPairRequestSchema,
    service: Annotated[
        LiveExtensionServiceInterface, Depends(get_live_extension_service)
    ],
) -> LiveExtensionPairSchema:
    try:
        result = await service.pair(payload.code, payload.device_name)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return LiveExtensionPairSchema.from_result(result, _catalog())


@user_router.post(
    "/pairing-codes",
    response_model=LiveExtensionPairingCodeSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_live_extension_pairing_code(
    payload: LiveExtensionPairingCodeCreateSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        LiveExtensionServiceInterface, Depends(get_live_extension_service)
    ],
) -> LiveExtensionPairingCodeSchema:
    try:
        pairing = await service.create_pairing_code(current_user.id, payload.overlay_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return LiveExtensionPairingCodeSchema.from_entity(pairing)


@user_router.get(
    "",
    response_model=list[LiveExtensionConnectionSchema],
)
async def list_live_extension_connections(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        LiveExtensionServiceInterface, Depends(get_live_extension_service)
    ],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[LiveExtensionConnectionSchema]:
    try:
        connections = await service.list_connections(
            current_user.id, skip=skip, limit=limit
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return [
        LiveExtensionConnectionSchema.from_entity(connection)
        for connection in connections
    ]


@user_router.delete(
    "/{connection_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def revoke_live_extension_connection(
    connection_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        LiveExtensionServiceInterface, Depends(get_live_extension_service)
    ],
) -> Response:
    try:
        await service.revoke_connection(current_user.id, connection_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
