from domain.entities import Transaction
from ports.services.crud import CrudServiceInterface


class TransactionServiceInterface(CrudServiceInterface[Transaction]):
    pass
