from abc import abstractmethod
from uuid import UUID

from domain.entities import Transaction
from domain.enums import TransactionType
from ports.services import ReadOnlyCrudServiceInterface


class TransactionServiceInterface(ReadOnlyCrudServiceInterface[Transaction]):
    @abstractmethod
    async def list_for_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        type: TransactionType | None = None,
    ) -> list[Transaction]: ...

    @abstractmethod
    async def count_for_user(
        self,
        user_id: UUID,
        type: TransactionType | None = None,
    ) -> int: ...
