from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from adapters.bot.container import ServicesScope
from ports.services import PaymentResultQueueInterface

Handler = Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]]


class DatabaseMiddleware(BaseMiddleware):
    """Expose short-lived service scopes to handlers.

    Handlers open a session only around individual service operations, so no
    database connection is held while awaiting Telegram API calls or retry
    backoff sleeps.
    """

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
        data["services_scope"] = self._services_scope
        if self._payment_retry_queue is not None:
            data["payment_retry_queue"] = self._payment_retry_queue
        return await handler(event, data)
