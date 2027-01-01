from adapters.api.dependencies import get_current_admin, get_payment_service
from adapters.api.routes import create_read_only_crud_router
from adapters.api.schemas.api import PaymentSchema

router = create_read_only_crud_router(
    prefix="/payments",
    tag="payments",
    service_dependency=get_payment_service,
    read_schema=PaymentSchema,
    read_dependency=get_current_admin,
)
