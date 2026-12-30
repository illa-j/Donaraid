from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    Query,
    WebSocket,
    WebSocketDisconnect,
)
from starlette.websockets import WebSocketState

from adapters.api.dependencies import (
    get_animation_service,
    get_character_service,
    get_collection_service,
    get_overlay_service,
)
from adapters.api.dependencies.errors import domain_error_to_http
from adapters.api.schemas.animation import AnimationSchema
from adapters.api.schemas.character import CharacterSchema
from adapters.api.schemas.collection import (
    CollectionSchema,
    PublicCollectionSchema,
)
from adapters.api.schemas.overlay import PublicOverlaySchema
from domain.entities import Animation, Character, Collection
from domain.exceptions import DomainError
from ports.services import (
    AnimationServiceInterface,
    CharacterServiceInterface,
    CollectionServiceInterface,
    OverlayServiceInterface,
)

router = APIRouter(prefix="/public", tags=["public"])


@router.get("/characters", response_model=list[CharacterSchema])
async def list_public_characters(
    service: Annotated[
        CharacterServiceInterface, Depends(get_character_service)
    ],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[Character]:
    try:
        return await service.list_public(skip=skip, limit=limit)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/characters/{character_id}", response_model=CharacterSchema)
async def get_public_character(
    character_id: UUID,
    service: Annotated[
        CharacterServiceInterface, Depends(get_character_service)
    ],
) -> Character:
    try:
        return await service.get_public(character_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get(
    "/characters/{character_id}/animations",
    response_model=list[AnimationSchema],
)
async def list_public_character_animations(
    character_id: UUID,
    service: Annotated[
        AnimationServiceInterface, Depends(get_animation_service)
    ],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[Animation]:
    try:
        return await service.list_public_by_character(
            character_id, skip=skip, limit=limit
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/animations/{animation_id}", response_model=AnimationSchema)
async def get_public_animation(
    animation_id: UUID,
    service: Annotated[
        AnimationServiceInterface, Depends(get_animation_service)
    ],
) -> Animation:
    try:
        return await service.get_public(animation_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/collections", response_model=list[CollectionSchema])
async def list_public_collections(
    service: Annotated[
        CollectionServiceInterface, Depends(get_collection_service)
    ],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[Collection]:
    try:
        return await service.list_public(skip=skip, limit=limit)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get(
    "/collections/{collection_id}", response_model=PublicCollectionSchema
)
async def get_public_collection(
    collection_id: UUID,
    service: Annotated[
        CollectionServiceInterface, Depends(get_collection_service)
    ],
) -> PublicCollectionSchema:
    try:
        collection = await service.get_public(collection_id)
        characters = await service.list_public_characters(collection_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return PublicCollectionSchema(
        id=collection.id,
        user_id=collection.user_id,
        name=collection.name,
        description=collection.description,
        is_public=collection.is_public,
        character_ids=[character.id for character in characters],
        created_at=collection.created_at,
        updated_at=collection.updated_at,
        characters=[
            CharacterSchema.model_validate(character)
            for character in characters
        ],
    )


@router.get(
    "/overlays/{token}", response_model=PublicOverlaySchema
)
async def get_public_overlay(
    token: str,
    service: Annotated[
        OverlayServiceInterface, Depends(get_overlay_service)
    ],
) -> PublicOverlaySchema:
    try:
        overlay, character, animations = await service.get_public(token)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return PublicOverlaySchema(
        id=overlay.id,
        character_id=overlay.character_id,
        is_active=overlay.is_active,
        character=CharacterSchema.model_validate(character),
        animations=[
            AnimationSchema.model_validate(animation)
            for animation in animations
        ],
    )


@router.websocket("/overlays/{token}/ws")
async def overlay_websocket(
    websocket: WebSocket,
    token: str,
    service: Annotated[
        OverlayServiceInterface, Depends(get_overlay_service)
    ],
) -> None:
    try:
        overlay, character, animations = await service.get_public(token)
    except DomainError:
        await websocket.close(code=1008)
        return

    await websocket.accept()
    snapshot = PublicOverlaySchema(
        id=overlay.id,
        character_id=overlay.character_id,
        is_active=overlay.is_active,
        character=CharacterSchema.model_validate(character),
        animations=[
            AnimationSchema.model_validate(animation)
            for animation in animations
        ],
    ).model_dump(mode="json")
    try:
        await websocket.send_json({"type": "snapshot", "overlay": snapshot})
        while websocket.client_state is WebSocketState.CONNECTED:
            message = await websocket.receive_text()
            if message == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        return
