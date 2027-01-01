from adapters.api.dependencies import get_character_service, get_current_admin
from adapters.api.routes import create_crud_router, create_user_crud_router
from adapters.api.schemas.api import (
    CharacterCreateSchema,
    CharacterSchema,
    CharacterUpdateSchema,
    UserCharacterCreateSchema,
    UserCharacterUpdateSchema,
)
from adapters.api.schemas.mappers import build_character, build_user_character

router = create_crud_router(
    prefix="/characters",
    tag="characters",
    service_dependency=get_character_service,
    create_schema=CharacterCreateSchema,
    update_schema=CharacterUpdateSchema,
    read_schema=CharacterSchema,
    read_dependency=get_current_admin,
    create_dependency=get_current_admin,
    update_dependency=get_current_admin,
    delete_dependency=get_current_admin,
    build_entity=build_character,
)

user_router = create_user_crud_router(
    prefix="/users/me/characters",
    tag="characters",
    service_dependency=get_character_service,
    create_schema=UserCharacterCreateSchema,
    update_schema=UserCharacterUpdateSchema,
    read_schema=CharacterSchema,
    build_entity=build_user_character,
)
