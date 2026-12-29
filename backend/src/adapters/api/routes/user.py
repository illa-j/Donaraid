from typing import Annotated
from uuid import UUID, uuid7

from fastapi import APIRouter, Depends, Query, Response, status

from adapters.api.dependencies import (
    get_current_admin,
    get_current_user,
    get_payment_service,
    get_user_service,
)
from adapters.api.routes.crud import domain_error_to_http
from adapters.api.schemas.auth import (
    GoogleAuthSchema,
    RefreshTokenSchema,
    TelegramAuthSchema,
    TokenResponseSchema,
)
from adapters.api.schemas.payment import (
    PaymentSchema,
    StarsInvoiceCreateSchema,
    StarsInvoiceSchema,
)
from adapters.api.schemas.user import (
    UserCreateSchema,
    UserProfileUpdateSchema,
    UserSchema,
    UserUpdateSchema,
)
from domain.entities import Admin, TokenResponse as DomainTokenResponse, User
from domain.enums import PaymentStatus
from domain.exceptions import DomainError, PaymentNotFoundError
from ports.services import PaymentServiceInterface, UserServiceInterface

router = APIRouter(prefix="/users", tags=["users"])


def _token_response(tokens: DomainTokenResponse) -> TokenResponseSchema:
    return TokenResponseSchema(
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
    )


@router.post("/auth/telegram", response_model=TokenResponseSchema)
async def login_telegram(
    payload: TelegramAuthSchema,
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> TokenResponseSchema:
    try:
        tokens = await service.login_telegram(
            payload.model_dump(exclude_none=True)
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return _token_response(tokens)


@router.post("/auth/google", response_model=TokenResponseSchema)
async def login_google(
    payload: GoogleAuthSchema,
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> TokenResponseSchema:
    try:
        tokens = await service.login_google(payload.credential)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return _token_response(tokens)


@router.post("/auth/refresh", response_model=TokenResponseSchema)
async def refresh(
    payload: RefreshTokenSchema,
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> TokenResponseSchema:
    try:
        tokens = await service.refresh(payload.refresh_token)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return _token_response(tokens)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    payload: RefreshTokenSchema,
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> Response:
    try:
        await service.logout(payload.refresh_token)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserSchema)
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    return current_user


@router.patch("/me", response_model=UserSchema)
async def update_me(
    payload: UserProfileUpdateSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.update_profile(
            current_user.id, **payload.model_dump(exclude_unset=True)
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.post("/me/link/telegram", response_model=UserSchema)
async def link_telegram(
    payload: TelegramAuthSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.link_telegram(
            current_user.id, payload.model_dump(exclude_none=True)
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.delete("/me/link/telegram", response_model=UserSchema)
async def unlink_telegram(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.unlink_telegram(current_user.id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.post("/me/link/google", response_model=UserSchema)
async def link_google(
    payload: GoogleAuthSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.link_google(current_user.id, payload.credential)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.delete("/me/link/google", response_model=UserSchema)
async def unlink_google(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.unlink_google(current_user.id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.post(
    "/me/payments/stars",
    response_model=StarsInvoiceSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_stars_invoice(
    payload: StarsInvoiceCreateSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        PaymentServiceInterface, Depends(get_payment_service)
    ],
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
    service: Annotated[
        PaymentServiceInterface, Depends(get_payment_service)
    ],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    payment_status: PaymentStatus | None = Query(default=None, alias="status"),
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
    service: Annotated[
        PaymentServiceInterface, Depends(get_payment_service)
    ],
):
    try:
        payment = await service.get_user_payment(
            current_user.id, payment_id
        )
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
    service: Annotated[
        PaymentServiceInterface, Depends(get_payment_service)
    ],
) -> Response:
    try:
        await service.cancel_pending(current_user.id, payment_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "",
    response_model=UserSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_user(
    payload: UserCreateSchema,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.create(User(id=uuid7(), **payload.model_dump()))
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("", response_model=list[UserSchema])
async def list_users(
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[User]:
    try:
        return await service.list(skip=skip, limit=limit)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/count", response_model=int)
async def count_users(
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> int:
    try:
        return await service.count()
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/{record_id}", response_model=UserSchema)
async def get_user(
    record_id: UUID,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.get(record_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.patch("/{record_id}", response_model=UserSchema)
async def update_user(
    record_id: UUID,
    payload: UserUpdateSchema,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.update(
            record_id, **payload.model_dump(exclude_unset=True)
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.delete(
    "/{record_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_user(
    record_id: UUID,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> Response:
    try:
        await service.delete(record_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{record_id}/block", response_model=UserSchema)
async def block_user(
    record_id: UUID,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.set_blocked(record_id, True)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.post("/{record_id}/unblock", response_model=UserSchema)
async def unblock_user(
    record_id: UUID,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.set_blocked(record_id, False)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
