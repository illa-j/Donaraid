from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject
from aiogram.types import User as TelegramUser

from adapters.bot.container import BotServices
from domain.entities import TelegramUserData

Handler = Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]]


class UserContextMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Handler,
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if isinstance(event, Message) and event.successful_payment is not None:
            return await handler(event, data)

        tg_user = data.get("event_from_user")
        services = data.get("services")
        if not isinstance(tg_user, TelegramUser) or not isinstance(
            services, BotServices
        ):
            return await handler(event, data)
        if tg_user.is_bot:
            return await handler(event, data)

        user = await services.user_service.ensure_bot_user(
            TelegramUserData(
                telegram_id=tg_user.id,
                first_name=tg_user.first_name,
                username=tg_user.username,
                last_name=tg_user.last_name,
                language_code=tg_user.language_code,
            )
        )
        data["user"] = user
        return await handler(event, data)
