from uuid import uuid7

from adapters.api.dependencies import get_current_admin, get_transaction_service
from adapters.api.routes.crud import create_crud_router
from adapters.api.schemas.transaction import (
    TransactionCreateSchema,
    TransactionSchema,
    TransactionUpdateSchema,
)
from domain.entities import Transaction


def _build_transaction(payload: TransactionCreateSchema) -> Transaction:
    return Transaction(id=uuid7(), **payload.model_dump())


router = create_crud_router(
    prefix="/transactions",
    tag="transactions",
    service_dependency=get_transaction_service,
    create_schema=TransactionCreateSchema,
    update_schema=TransactionUpdateSchema,
    read_schema=TransactionSchema,
    read_dependency=get_current_admin,
    create_dependency=get_current_admin,
    update_dependency=get_current_admin,
    delete_dependency=get_current_admin,
    build_entity=_build_transaction,
)
