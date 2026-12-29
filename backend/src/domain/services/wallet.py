from domain.entities import Wallet
from domain.services.crud import CrudService
from ports.repositories import WalletRepositoryInterface
from ports.services import WalletServiceInterface


class WalletService(CrudService[Wallet], WalletServiceInterface):
    repository: WalletRepositoryInterface
