from uuid import UUID

from domain.entities import Overlay
from domain.exceptions import NotFoundError
from domain.services.owned import UserOwnedService
from ports.repositories import (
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
        uow: UnitOfWorkInterface,
    ) -> None:
        super().__init__(repository, uow)
        self.character_repository = character_repository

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
