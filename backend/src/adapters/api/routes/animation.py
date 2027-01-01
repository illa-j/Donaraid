from adapters.api.dependencies import get_animation_service, get_current_admin
from adapters.api.routes import create_crud_router, create_user_crud_router
from adapters.api.schemas.api import (
    AnimationCreateSchema,
    AnimationSchema,
    AnimationUpdateSchema,
    UserAnimationCreateSchema,
    UserAnimationUpdateSchema,
)
from adapters.api.schemas.mappers import build_animation, build_user_animation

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
    build_entity=build_animation,
)

user_router = create_user_crud_router(
    prefix="/users/me/animations",
    tag="animations",
    service_dependency=get_animation_service,
    create_schema=UserAnimationCreateSchema,
    update_schema=UserAnimationUpdateSchema,
    read_schema=AnimationSchema,
    build_entity=build_user_animation,
)
