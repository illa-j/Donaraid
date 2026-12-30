from uuid import UUID

from domain.entities import Transaction
from domain.enums import TransactionType
from domain.services import ReadOnlyCrudService
from ports.repositories import TransactionRepositoryInterface
from ports.services import TransactionServiceInterface


class TransactionService(ReadOnlyCrudService[Transaction], TransactionServiceInterface):
    repository: TransactionRepositoryInterface

    async def list_for_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        type: TransactionType | None = None,
    ) -> list[Transaction]:
        return await self.repository.list_by_user(
            user_id, skip=skip, limit=limit, type=type
        )

    async def count_for_user(
        self,
        user_id: UUID,
        type: TransactionType | None = None,
    ) -> int:
        return await self.repository.count_by_user(user_id, type=type)
