from abc import abstractmethod
from uuid import UUID

from domain.entities import Wallet
from ports.services.crud import CrudServiceInterface


class WalletServiceInterface(CrudServiceInterface[Wallet]):
    @abstractmethod
    async def get_for_user(self, user_id: UUID) -> Wallet: ...
