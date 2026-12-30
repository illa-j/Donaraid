from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from adapters.bot.container import BotServices
from ports.services import PaymentResultQueueInterface

ServicesScope = Callable[[], AbstractAsyncContextManager[BotServices]]
Handler = Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]]


class DatabaseMiddleware(BaseMiddleware):
    def __init__(
        self,
        services_scope: ServicesScope,
        *,
        payment_retry_queue: PaymentResultQueueInterface | None = None,
    ) -> None:
        self._services_scope = services_scope
        self._payment_retry_queue = payment_retry_queue

    async def __call__(
        self,
        handler: Handler,
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        async with self._services_scope() as services:
            data["services"] = services
            data["user_service"] = services.user_service
            data["payment_service"] = services.payment_service
            data["wallet_service"] = services.wallet_service
            if self._payment_retry_queue is not None:
                data["payment_retry_queue"] = self._payment_retry_queue
            return await handler(event, data)
