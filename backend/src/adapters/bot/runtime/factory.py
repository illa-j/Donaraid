from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.base import BaseSession
from aiogram.enums import ParseMode
from aiogram.fsm.storage.base import BaseStorage
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand
from redis.asyncio import Redis

from adapters.bot.handlers import (
    create_common_router,
    create_payments_router,
    create_profile_router,
)
from adapters.bot.middlewares import (
    DatabaseMiddleware,
    ServicesScope,
    ThrottlingMiddleware,
    UserContextMiddleware,
    handle_error,
)
from adapters.settings import settings
from ports.services import PaymentResultQueueInterface

BOT_COMMANDS = [
    BotCommand(command="start", description="Відкрити меню"),
    BotCommand(command="buy", description="Купити кредити"),
    BotCommand(command="wallet", description="Перевірити баланс"),
    BotCommand(command="help", description="Допомога"),
    BotCommand(command="cancel", description="Скасувати дію"),
]

ALLOWED_UPDATES = ["message", "callback_query", "pre_checkout_query"]


def build_bot(
    token: str | None = None,
    *,
    session: BaseSession | None = None,
) -> Bot:
    bot_token = (
        token
        if token is not None
        else settings.TELEGRAM_SETTINGS.TELEGRAM_BOT_TOKEN.get_secret_value()
    ).strip()
    if not bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured")
    return Bot(
        token=bot_token,
        session=session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def build_dispatcher(
    services_scope: ServicesScope,
    *,
    storage: BaseStorage | None = None,
    throttle_seconds: float | None = None,
    redis_client: Redis | None = None,
    payment_retry_queue: PaymentResultQueueInterface | None = None,
) -> Dispatcher:
    interval = (
        throttle_seconds
        if throttle_seconds is not None
        else settings.TELEGRAM_BOT_SETTINGS.TELEGRAM_BOT_THROTTLE_SECONDS
    )
    dispatcher = Dispatcher(storage=storage or MemoryStorage())
    dispatcher.update.outer_middleware(
        DatabaseMiddleware(
            services_scope,
            payment_retry_queue=payment_retry_queue,
        )
    )

    throttling = ThrottlingMiddleware(interval, redis_client=redis_client)
    user_context = UserContextMiddleware()
    for observer in (dispatcher.message, dispatcher.callback_query):
        observer.middleware(throttling)
        observer.middleware(user_context)

    dispatcher.include_routers(
        create_payments_router(),
        create_profile_router(),
        create_common_router(),
    )
    dispatcher.errors.register(handle_error)
    return dispatcher
