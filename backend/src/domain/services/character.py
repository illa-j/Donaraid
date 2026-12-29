from uuid import UUID

from domain.entities import Character
from domain.exceptions import NotFoundError
from domain.services.owned import UserOwnedService
from ports.repositories import CharacterRepositoryInterface
from ports.services import CharacterServiceInterface


class CharacterService(
    UserOwnedService[Character], CharacterServiceInterface
):
    repository: CharacterRepositoryInterface

    async def list_public(
        self, skip: int = 0, limit: int = 100
    ) -> list[Character]:
        return await self.repository.list_public(skip=skip, limit=limit)

    async def get_public(self, character_id: UUID) -> Character:
        character = await self.repository.find_public_by_id(character_id)
        if character is None:
            raise NotFoundError("Character not found")
        return character
