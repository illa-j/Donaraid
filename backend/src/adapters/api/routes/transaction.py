from adapters.api.dependencies import get_current_admin, get_transaction_service
from adapters.api.routes import create_read_only_crud_router
from adapters.api.schemas.api import TransactionSchema

router = create_read_only_crud_router(
    prefix="/transactions",
    tag="transactions",
    service_dependency=get_transaction_service,
    read_schema=TransactionSchema,
    read_dependency=get_current_admin,
)
