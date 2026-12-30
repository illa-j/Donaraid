from uuid import UUID, uuid7

from adapters.api.dependencies import get_animation_service, get_current_admin
from adapters.api.routes import create_crud_router, create_user_crud_router
from adapters.schemas.api import (
    AnimationCreateSchema,
    AnimationSchema,
    AnimationUpdateSchema,
    UserAnimationCreateSchema,
    UserAnimationUpdateSchema,
)
from domain.entities import Animation


def _build_animation(payload: AnimationCreateSchema) -> Animation:
    return Animation(id=uuid7(), **payload.model_dump())


def _build_user_animation(payload: UserAnimationCreateSchema, _: UUID) -> Animation:
    return Animation(id=uuid7(), **payload.model_dump())


router = create_crud_router(
    prefix="/animations",
    tag="animations",
    service_dependency=get_animation_service,
    create_schema=AnimationCreateSchema,
    update_schema=AnimationUpdateSchema,
    read_schema=AnimationSchema,
    read_dependency=get_current_admin,
    create_dependency=get_current_admin,
    update_dependency=get_current_admin,
    delete_dependency=get_current_admin,
    build_entity=_build_animation,
)

user_router = create_user_crud_router(
    prefix="/users/me/animations",
    tag="animations",
    service_dependency=get_animation_service,
    create_schema=UserAnimationCreateSchema,
    update_schema=UserAnimationUpdateSchema,
    read_schema=AnimationSchema,
    build_entity=_build_user_animation,
)
