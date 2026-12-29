from uuid import uuid7

from adapters.api.dependencies import get_current_admin, get_wallet_service
from adapters.api.routes.crud import create_crud_router
from adapters.api.schemas.wallet import (
    WalletCreateSchema,
    WalletSchema,
    WalletUpdateSchema,
)
from domain.entities import Wallet


def _build_wallet(payload: WalletCreateSchema) -> Wallet:
    return Wallet(id=uuid7(), **payload.model_dump())


router = create_crud_router(
    prefix="/wallets",
    tag="wallets",
    service_dependency=get_wallet_service,
    create_schema=WalletCreateSchema,
    update_schema=WalletUpdateSchema,
    read_schema=WalletSchema,
    read_dependency=get_current_admin,
    create_dependency=get_current_admin,
    update_dependency=get_current_admin,
    delete_dependency=get_current_admin,
    build_entity=_build_wallet,
)
