from abc import abstractmethod
from uuid import UUID

from domain.entities import Transaction, Wallet
from domain.enums import TransactionType
from ports.repositories.crud import CrudRepositoryInterface


class WalletRepositoryInterface(CrudRepositoryInterface[Wallet]):
    @abstractmethod
    async def get_by_user_id(self, user_id: UUID) -> Wallet | None: ...

    @abstractmethod
    async def get_by_user_id_for_update(self, user_id: UUID) -> Wallet | None: ...

    @abstractmethod
    async def credit(
        self,
        user_id: UUID,
        amount: int,
        *,
        type: TransactionType = TransactionType.TOP_UP,
        description: str | None = None,
        payment_id: UUID | None = None,
        generation_id: UUID | None = None,
    ) -> Transaction: ...

    @abstractmethod
    async def debit(
        self,
        user_id: UUID,
        amount: int,
        *,
        type: TransactionType = TransactionType.SPEND,
        description: str | None = None,
        payment_id: UUID | None = None,
        generation_id: UUID | None = None,
    ) -> Transaction: ...
