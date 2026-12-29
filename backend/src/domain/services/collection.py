from uuid import UUID

from domain.entities import Character, Collection
from domain.exceptions import NotFoundError
from domain.services.owned import UserOwnedService
from ports.repositories import CollectionRepositoryInterface
from ports.services import CollectionServiceInterface


class CollectionService(
    UserOwnedService[Collection], CollectionServiceInterface
):
    repository: CollectionRepositoryInterface

    async def list_public(
        self, skip: int = 0, limit: int = 100
    ) -> list[Collection]:
        return await self.repository.list_public(skip=skip, limit=limit)

    async def get_public(self, collection_id: UUID) -> Collection:
        collection = await self.repository.find_public_by_id(collection_id)
        if collection is None:
            raise NotFoundError("Collection not found")
        return collection

    async def list_public_characters(
        self, collection_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Character]:
        return await self.repository.list_public_characters(
            collection_id, skip=skip, limit=limit
        )
