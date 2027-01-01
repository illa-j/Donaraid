from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Query,
)

from adapters.api.dependencies import (
    get_current_user,
    get_transaction_service,
    get_user_service,
    get_wallet_service,
)
from adapters.api.routes import domain_error_to_http
from adapters.api.schemas.api import (
    GoogleAuthSchema,
    TelegramAuthSchema,
    TransactionSchema,
    UserProfileUpdateSchema,
    UserSchema,
    WalletSchema,
)
from domain.entities import Transaction, User, Wallet
from domain.enums import TransactionType
from domain.exceptions import DomainError
from ports.services import (
    TransactionServiceInterface,
    UserServiceInterface,
    WalletServiceInterface,
)

router = APIRouter(tags=["users"])


@router.get("/me", response_model=UserSchema)
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    return current_user


@router.get("/me/wallet", response_model=WalletSchema)
async def get_my_wallet(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[WalletServiceInterface, Depends(get_wallet_service)],
) -> Wallet:
    try:
        return await service.get_for_user(current_user.id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/me/transactions", response_model=list[TransactionSchema])
async def list_my_transactions(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[TransactionServiceInterface, Depends(get_transaction_service)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    transaction_type: Annotated[TransactionType | None, Query(alias="type")] = None,
) -> list[Transaction]:
    try:
        return await service.list_for_user(
            current_user.id,
            skip=skip,
            limit=limit,
            type=transaction_type,
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/me/transactions/count", response_model=int)
async def count_my_transactions(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[TransactionServiceInterface, Depends(get_transaction_service)],
    transaction_type: Annotated[TransactionType | None, Query(alias="type")] = None,
) -> int:
    try:
        return await service.count_for_user(current_user.id, type=transaction_type)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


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
