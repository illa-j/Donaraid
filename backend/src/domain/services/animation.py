from uuid import UUID

from domain.entities import Animation
from domain.exceptions import NotFoundError
from domain.services.owned import UserOwnedService
from ports.repositories import (
    AnimationRepositoryInterface,
    CharacterRepositoryInterface,
    UnitOfWorkInterface,
)
from ports.services import AnimationServiceInterface


class AnimationService(
    UserOwnedService[Animation], AnimationServiceInterface
):
    repository: AnimationRepositoryInterface

    def __init__(
        self,
        repository: AnimationRepositoryInterface,
        character_repository: CharacterRepositoryInterface,
        uow: UnitOfWorkInterface,
    ) -> None:
        super().__init__(repository, uow)
        self.character_repository = character_repository

    async def validate_create(self, entity: Animation) -> None:
        character = await self.character_repository.get_by_id(
            entity.character_id
        )
        if character is None:
            raise NotFoundError("Character not found")

    async def validate_user_create(
        self, user_id: UUID, entity: Animation
    ) -> None:
        character = await self.character_repository.find_by_id_for_user(
            entity.character_id, user_id
        )
        if character is None:
            raise NotFoundError("Character not found")

    async def validate_update(
        self, entity: Animation, fields: dict[str, object]
    ) -> None:
        if "character_id" in fields and fields["character_id"] is not None:
            character = await self.character_repository.get_by_id(
                fields["character_id"]  # type: ignore[arg-type]
            )
            if character is None:
                raise NotFoundError("Character not found")

    async def list_public_by_character(
        self,
        character_id: UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Animation]:
        character = await self.character_repository.find_public_by_id(
            character_id
        )
        if character is None:
            raise NotFoundError("Character not found")
        return await self.repository.list_by_character(
            character_id, skip=skip, limit=limit
        )

    async def get_public(self, animation_id: UUID) -> Animation:
        animation = await self.repository.find_public_by_id(animation_id)
        if animation is None:
            raise NotFoundError("Animation not found")
        return animation
