from uuid import UUID, uuid7

from adapters.api.dependencies import get_current_admin, get_generation_service
from adapters.api.routes import create_crud_router, create_user_crud_router
from adapters.api.schemas import (
    GenerationCreateSchema,
    GenerationSchema,
    GenerationUpdateSchema,
    UserGenerationCreateSchema,
    UserGenerationUpdateSchema,
)
from domain.entities import Generation


def _build_generation(payload: GenerationCreateSchema) -> Generation:
    return Generation(id=uuid7(), **payload.model_dump())


def _build_user_generation(
    payload: UserGenerationCreateSchema, user_id: UUID
) -> Generation:
    return Generation(id=uuid7(), user_id=user_id, **payload.model_dump())


router = create_crud_router(
    prefix="/generations",
    tag="generations",
    service_dependency=get_generation_service,
    create_schema=GenerationCreateSchema,
    update_schema=GenerationUpdateSchema,
    read_schema=GenerationSchema,
    read_dependency=get_current_admin,
    create_dependency=get_current_admin,
    update_dependency=get_current_admin,
    delete_dependency=get_current_admin,
    build_entity=_build_generation,
)

user_router = create_user_crud_router(
    prefix="/users/me/generations",
    tag="generations",
    service_dependency=get_generation_service,
    create_schema=UserGenerationCreateSchema,
    update_schema=UserGenerationUpdateSchema,
    read_schema=GenerationSchema,
    build_entity=_build_user_generation,
)
