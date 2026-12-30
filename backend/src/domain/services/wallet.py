from uuid import UUID

from domain.entities import Wallet
from domain.exceptions import NotFoundError
from domain.services.crud import CrudService
from ports.repositories import WalletRepositoryInterface
from ports.services import WalletServiceInterface


class WalletService(CrudService[Wallet], WalletServiceInterface):
    repository: WalletRepositoryInterface

    async def get_for_user(self, user_id: UUID) -> Wallet:
        wallet = await self.repository.get_by_user_id(user_id)
        if wallet is None:
            raise NotFoundError("Wallet not found")
        return wallet
