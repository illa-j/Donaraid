from uuid import UUID, uuid7

from adapters.api.dependencies import get_collection_service, get_current_admin
from adapters.api.routes.crud import create_crud_router, create_user_crud_router
from adapters.api.schemas.collection import (
    CollectionCreateSchema,
    CollectionSchema,
    CollectionUpdateSchema,
    UserCollectionCreateSchema,
)
from domain.entities import Collection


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
