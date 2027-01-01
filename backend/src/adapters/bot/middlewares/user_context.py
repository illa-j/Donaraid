from collections.abc import Awaitable, Callable
from typing import Any, cast

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject
from aiogram.types import User as TelegramUser

from adapters.bot.container import BotServices, ServicesScope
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
        services_scope = data.get("services_scope")
        services = data.get("services")
        if not isinstance(tg_user, TelegramUser) or tg_user.is_bot:
            return await handler(event, data)
        if not callable(services_scope) and not isinstance(services, BotServices):
            return await handler(event, data)

        user_data = TelegramUserData(
            telegram_id=tg_user.id,
            first_name=tg_user.first_name,
            username=tg_user.username,
            last_name=tg_user.last_name,
            language_code=tg_user.language_code,
        )
        if callable(services_scope):
            async with cast(ServicesScope, services_scope)() as scoped:
                user = await scoped.user_service.ensure_bot_user(user_data)
        else:
            assert isinstance(services, BotServices)
            user = await services.user_service.ensure_bot_user(user_data)
        data["user"] = user
        return await handler(event, data)
