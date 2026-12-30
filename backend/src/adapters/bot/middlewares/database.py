from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from adapters.bot.container import BotServices

ServicesScope = Callable[[], AbstractAsyncContextManager[BotServices]]
Handler = Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]]


class DatabaseMiddleware(BaseMiddleware):
    def __init__(self, services_scope: ServicesScope) -> None:
        self._services_scope = services_scope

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
            return await handler(event, data)
