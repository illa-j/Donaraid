from uuid import uuid7

from adapters.api.dependencies import get_current_admin, get_payment_service
from adapters.api.routes.crud import create_crud_router
from adapters.api.schemas.payment import (
    PaymentCreateSchema,
    PaymentSchema,
    PaymentUpdateSchema,
)
from domain.entities import Payment


def _build_payment(payload: PaymentCreateSchema) -> Payment:
    return Payment(id=uuid7(), **payload.model_dump())


router = create_crud_router(
    prefix="/payments",
    tag="payments",
    service_dependency=get_payment_service,
    create_schema=PaymentCreateSchema,
    update_schema=PaymentUpdateSchema,
    read_schema=PaymentSchema,
    read_dependency=get_current_admin,
    create_dependency=get_current_admin,
    update_dependency=get_current_admin,
    delete_dependency=get_current_admin,
    build_entity=_build_payment,
)
