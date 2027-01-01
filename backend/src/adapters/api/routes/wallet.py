from typing import Annotated
from uuid import UUID

from fastapi import Depends

from adapters.api.dependencies import (
    domain_error_to_http,
    get_current_admin,
    get_current_owner,
    get_wallet_service,
)
from adapters.api.routes import create_read_only_crud_router
from adapters.api.schemas.api import WalletAdjustmentSchema, WalletSchema
from domain.entities import Admin, Wallet
from domain.exceptions import DomainError
from ports.services import WalletServiceInterface

router = create_read_only_crud_router(
    prefix="/wallets",
    tag="wallets",
    service_dependency=get_wallet_service,
    read_schema=WalletSchema,
    read_dependency=get_current_admin,
)


@router.post(
    "/{user_id}/adjustments",
    response_model=WalletSchema,
)
async def adjust_wallet(
    user_id: UUID,
    payload: WalletAdjustmentSchema,
    current_admin: Annotated[Admin, Depends(get_current_owner)],
    service: Annotated[WalletServiceInterface, Depends(get_wallet_service)],
) -> Wallet:
    try:
        return await service.adjust_balance(
            user_id,
            payload.amount,
            reason=payload.reason,
            actor_id=current_admin.id,
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
