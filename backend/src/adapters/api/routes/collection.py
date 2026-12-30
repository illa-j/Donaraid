from typing import Annotated
from uuid import UUID, uuid7

from fastapi import APIRouter, Depends

from adapters.api.dependencies import (
    get_collection_service,
    get_current_admin,
    get_current_user,
)
from adapters.api.dependencies.errors import domain_error_to_http
from adapters.api.routes.crud import create_crud_router, create_user_crud_router
from adapters.api.schemas.collection import (
    CollectionCreateSchema,
    CollectionSchema,
    CollectionUpdateSchema,
    UserCollectionCreateSchema,
)
from domain.entities import Collection, User
from domain.exceptions import DomainError
from ports.services import CollectionServiceInterface


def _build_collection(payload: CollectionCreateSchema) -> Collection:
    return Collection(id=uuid7(), **payload.model_dump())


def _build_user_collection(
    payload: UserCollectionCreateSchema, user_id: UUID
) -> Collection:
    return Collection(id=uuid7(), user_id=user_id, **payload.model_dump())


router = create_crud_router(
    prefix="/collections",
    tag="collections",
    service_dependency=get_collection_service,
    create_schema=CollectionCreateSchema,
    update_schema=CollectionUpdateSchema,
    read_schema=CollectionSchema,
    read_dependency=get_current_admin,
    create_dependency=get_current_admin,
    update_dependency=get_current_admin,
    delete_dependency=get_current_admin,
    build_entity=_build_collection,
)

user_router = create_user_crud_router(
    prefix="/users/me/collections",
    tag="collections",
    service_dependency=get_collection_service,
    create_schema=UserCollectionCreateSchema,
    update_schema=CollectionUpdateSchema,
    read_schema=CollectionSchema,
    build_entity=_build_user_collection,
)


@router.post(
    "/{collection_id}/characters/{character_id}",
    response_model=CollectionSchema,
)
async def add_collection_character(
    collection_id: UUID,
    character_id: UUID,
    _: Annotated[object, Depends(get_current_admin)],
    service: Annotated[
        CollectionServiceInterface, Depends(get_collection_service)
    ],
) -> Collection:
    try:
        return await service.add_character(collection_id, character_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.delete(
    "/{collection_id}/characters/{character_id}",
    response_model=CollectionSchema,
)
async def remove_collection_character(
    collection_id: UUID,
    character_id: UUID,
    _: Annotated[object, Depends(get_current_admin)],
    service: Annotated[
        CollectionServiceInterface, Depends(get_collection_service)
    ],
) -> Collection:
    try:
        return await service.remove_character(collection_id, character_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@user_router.post(
    "/{collection_id}/characters/{character_id}",
    response_model=CollectionSchema,
)
async def add_my_collection_character(
    collection_id: UUID,
    character_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        CollectionServiceInterface, Depends(get_collection_service)
    ],
) -> Collection:
    try:
        return await service.add_character_for_user(
            current_user.id, collection_id, character_id
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@user_router.delete(
    "/{collection_id}/characters/{character_id}",
    response_model=CollectionSchema,
)
async def remove_my_collection_character(
    collection_id: UUID,
    character_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        CollectionServiceInterface, Depends(get_collection_service)
    ],
) -> Collection:
    try:
        return await service.remove_character_for_user(
            current_user.id, collection_id, character_id
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
