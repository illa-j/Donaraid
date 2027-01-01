from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass

from ports.services import (
    PaymentServiceInterface,
    UserServiceInterface,
    WalletServiceInterface,
)


@dataclass(frozen=True)
class BotServices:
    user_service: UserServiceInterface
    payment_service: PaymentServiceInterface
    wallet_service: WalletServiceInterface


ServicesScope = Callable[[], AbstractAsyncContextManager[BotServices]]
