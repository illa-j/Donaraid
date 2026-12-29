from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from adapters.api.dependencies import (
    get_animation_service,
    get_character_service,
    get_collection_service,
)
from adapters.api.dependencies.errors import domain_error_to_http
from adapters.api.schemas.animation import AnimationSchema
from adapters.api.schemas.character import CharacterSchema
from adapters.api.schemas.collection import (
    CollectionSchema,
    PublicCollectionSchema,
)
from domain.entities import Animation, Character, Collection
from domain.exceptions import DomainError
from ports.services import (
    AnimationServiceInterface,
    CharacterServiceInterface,
    CollectionServiceInterface,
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
        created_at=collection.created_at,
        updated_at=collection.updated_at,
        characters=[
            CharacterSchema.model_validate(character)
            for character in characters
        ],
    )
