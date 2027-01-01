from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    Query,
    Response,
    status,
)

from adapters.api.dependencies import (
    get_current_user,
    get_payment_service,
)
from adapters.api.routes import domain_error_to_http
from adapters.api.schemas.api import (
    PaymentSchema,
    StarsInvoiceCreateSchema,
    StarsInvoiceSchema,
)
from domain.entities import User
from domain.enums import PaymentStatus
from domain.exceptions import DomainError, PaymentNotFoundError
from ports.services import (
    PaymentServiceInterface,
)

router = APIRouter(tags=["users"])


@router.post(
    "/me/payments/stars",
    response_model=StarsInvoiceSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_stars_invoice(
    payload: StarsInvoiceCreateSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[PaymentServiceInterface, Depends(get_payment_service)],
) -> StarsInvoiceSchema:
    try:
        invoice = await service.create_stars_invoice(
            current_user,
            payload.credits,
            title="Donaraid credits",
            description=f"{payload.credits} credit(s) for Donaraid",
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return StarsInvoiceSchema(
        payment_id=invoice.payment_id,
        invoice_link=invoice.invoice_link,
        stars=invoice.stars,
        credits=invoice.credits,
    )


@router.get("/me/payments", response_model=list[PaymentSchema])
async def list_my_payments(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[PaymentServiceInterface, Depends(get_payment_service)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    payment_status: Annotated[PaymentStatus | None, Query(alias="status")] = None,
) -> list:
    try:
        return await service.list_user_payments(
            current_user.id,
            skip=skip,
            limit=limit,
            status=payment_status,
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/me/payments/{payment_id}", response_model=PaymentSchema)
async def get_my_payment(
    payment_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[PaymentServiceInterface, Depends(get_payment_service)],
):
    try:
        payment = await service.get_user_payment(current_user.id, payment_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    if payment is None:
        raise domain_error_to_http(PaymentNotFoundError())
    return payment


@router.post(
    "/me/payments/{payment_id}/cancel",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def cancel_my_payment(
    payment_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[PaymentServiceInterface, Depends(get_payment_service)],
) -> Response:
    try:
        await service.cancel_pending(current_user.id, payment_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
