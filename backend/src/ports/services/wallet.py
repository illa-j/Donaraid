from domain.entities import Wallet
from ports.services.crud import CrudServiceInterface


class WalletServiceInterface(CrudServiceInterface[Wallet]):
    pass
