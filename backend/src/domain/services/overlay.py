from uuid import UUID

from domain.entities import Animation, Character, Overlay
from domain.exceptions import NotFoundError
from domain.services.owned import UserOwnedService
from ports.repositories import (
    AnimationRepositoryInterface,
    CharacterRepositoryInterface,
    OverlayRepositoryInterface,
    UnitOfWorkInterface,
)
from ports.services import OverlayServiceInterface


class OverlayService(
    UserOwnedService[Overlay], OverlayServiceInterface
):
    repository: OverlayRepositoryInterface

    def __init__(
        self,
        repository: OverlayRepositoryInterface,
        character_repository: CharacterRepositoryInterface,
        animation_repository: AnimationRepositoryInterface,
        uow: UnitOfWorkInterface,
    ) -> None:
        super().__init__(repository, uow)
        self.character_repository = character_repository
        self.animation_repository = animation_repository

    async def validate_create(self, entity: Overlay) -> None:
        character = await self.character_repository.find_by_id_for_user(
            entity.character_id, entity.user_id
        )
        if character is None:
            raise NotFoundError("Character not found")

    async def validate_update(
        self, entity: Overlay, fields: dict[str, object]
    ) -> None:
        if "character_id" in fields and fields["character_id"] is not None:
            character = await self.character_repository.find_by_id_for_user(
                fields["character_id"],  # type: ignore[arg-type]
                entity.user_id,
            )
            if character is None:
                raise NotFoundError("Character not found")

    async def get_public(
        self, token: str
    ) -> tuple[Overlay, Character, list[Animation]]:
        overlay = await self.repository.find_by_token(token)
        if overlay is None or not overlay.is_active:
            raise NotFoundError("Overlay not found")
        character = await self.character_repository.get_by_id(
            overlay.character_id
        )
        if character is None:
            raise NotFoundError("Character not found")
        animations = await self.animation_repository.list_by_character(
            character.id
        )
        return overlay, character, animations
