from domain.entities import Transaction
from domain.services.crud import CrudService
from ports.repositories import TransactionRepositoryInterface
from ports.services import TransactionServiceInterface


class TransactionService(CrudService[Transaction], TransactionServiceInterface):
    repository: TransactionRepositoryInterface
