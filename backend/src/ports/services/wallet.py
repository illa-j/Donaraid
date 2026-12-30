from abc import abstractmethod
from uuid import UUID

from domain.entities import Wallet
from ports.services import ReadOnlyCrudServiceInterface


class WalletServiceInterface(ReadOnlyCrudServiceInterface[Wallet]):
    @abstractmethod
    async def get_for_user(self, user_id: UUID) -> Wallet: ...

    @abstractmethod
    async def adjust_balance(
        self,
        user_id: UUID,
        amount: int,
        *,
        reason: str,
        actor_id: UUID | None = None,
    ) -> Wallet: ...
