from abc import abstractmethod
from uuid import UUID

from domain.entities import Transaction
from domain.enums import TransactionType
from ports.repositories.crud import CrudRepositoryInterface


class TransactionRepositoryInterface(CrudRepositoryInterface[Transaction]):
    @abstractmethod
    async def list_by_wallet(
        self,
        wallet_id: UUID,
        skip: int = 0,
        limit: int = 100,
        type: TransactionType | None = None,
    ) -> list[Transaction]: ...

    @abstractmethod
    async def list_by_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        type: TransactionType | None = None,
    ) -> list[Transaction]: ...

    @abstractmethod
    async def count_by_user(
        self,
        user_id: UUID,
        type: TransactionType | None = None,
    ) -> int: ...

    @abstractmethod
    async def list_by_payment(self, payment_id: UUID) -> list[Transaction]: ...
