from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any, cast
from unittest.mock import AsyncMock
from uuid import uuid7

import pytest
from aiogram.types import Message, TelegramObject

from adapters.bot import build_bot
from adapters.bot.container import BotContainer
from adapters.bot.middlewares import ThrottlingMiddleware, UserContextMiddleware
from adapters.bot.texts import uk
from adapters.settings import TelegramBotSettings, settings
from domain.entities import Payment, User
from domain.enums import PaymentStatus
from domain.exceptions import (
    AccountBlockedError,
    ConflictError,
    PaymentProviderError,
    PendingInvoiceExistsError,
    ValidationError,
)
from tests.support import (
    FakeBotSession,
    make_fake_services,
    message_update,
    successful_payment_update,
)


def test_build_bot_requires_token() -> None:
    with pytest.raises(RuntimeError, match="TELEGRAM_BOT_TOKEN"):
        build_bot("   ")
    bot = build_bot("123456:TEST", session=FakeBotSession())
    assert bot.id == 123456


def test_telegram_bot_settings_parse_packages() -> None:
    config = TelegramBotSettings(
        _env_file=None,  # pyright: ignore[reportCallIssue]
        TELEGRAM_BOT_CREDIT_PACKAGES=" 100, 0, invalid, 500 ",
        TELEGRAM_BOT_THROTTLE_SECONDS=1.5,
    )
    assert config.credit_packages == [100, 500]
    assert config.TELEGRAM_BOT_THROTTLE_SECONDS == 1.5
    assert (
        TelegramBotSettings(
            _env_file=None,  # pyright: ignore[reportCallIssue]
            TELEGRAM_BOT_CREDIT_PACKAGES="",
        ).credit_packages
        == []
    )


async def test_bot_container_services_scope_and_close(monkeypatch) -> None:
    import adapters.bot.container as factory_module

    provider = AsyncMock()
    container = BotContainer(provider=provider)
    services, *_ = make_fake_services()

    @asynccontextmanager
    async def fake_session_scope():
        yield cast(Any, object())

    monkeypatch.setattr(factory_module, "session_scope", fake_session_scope)
    monkeypatch.setattr(container, "services_for", lambda _db: services)
    async with container.services_scope() as scoped:
        assert scoped is services
    await container.close()
    provider.close.assert_awaited_once()

    close_mock = AsyncMock()
    monkeypatch.setattr(
        factory_module,
        "get_telegram_stars_payments",
        lambda: provider,
    )
    monkeypatch.setattr(
        factory_module,
        "close_telegram_stars_payments",
        close_mock,
    )
    default_container = BotContainer()
    await default_container.close()
    close_mock.assert_awaited_once()


async def test_polling_runs_bot_setup_and_closes_container(monkeypatch) -> None:
    import adapters.bot.polling as polling_module

    calls: list[tuple[str, Any]] = []

    class FakeBot:
        async def delete_webhook(self, *, drop_pending_updates: bool = False) -> bool:
            calls.append(("delete_webhook", drop_pending_updates))
            return True

        async def set_my_commands(self, commands) -> bool:
            calls.append(("set_my_commands", list(commands)))
            return True

    class FakeDispatcher:
        async def start_polling(self, bot, *, allowed_updates) -> None:
            calls.append(("start_polling", list(allowed_updates)))

    services, *_ = make_fake_services()

    class FakeContainer:
        closed = False

        @asynccontextmanager
        async def services_scope(self):
            yield services

        async def close(self) -> None:
            self.closed = True

    class FakeRedisStorage:
        def __init__(self) -> None:
            self.closed = False

        @classmethod
        def from_url(cls, url: str) -> FakeRedisStorage:
            calls.append(("redis_storage", url))
            return cls()

        async def close(self) -> None:
            calls.append(("redis_storage_close", None))
            self.closed = True

    class FakeRedisClient:
        async def set(self, *args, **kwargs) -> bool:
            calls.append(("redis_lock_acquire", args[0]))
            return True

        async def eval(self, *args, **kwargs):
            calls.append(("redis_lock_eval", args[1]))
            return 1

        async def aclose(self) -> None:
            calls.append(("redis_close", None))

    class FakeRedis:
        @classmethod
        def from_url(cls, url: str, **kwargs) -> FakeRedisClient:
            calls.append(("redis_client", url))
            return FakeRedisClient()

    fake_container = FakeContainer()
    monkeypatch.setattr(polling_module, "BotContainer", lambda: fake_container)
    monkeypatch.setattr(polling_module, "build_bot", lambda: FakeBot())

    def fake_build_dispatcher(
        services_scope,
        *,
        storage,
        redis_client=None,
        payment_retry_queue=None,
    ):
        calls.append(("payment_retry_queue", type(payment_retry_queue).__name__))
        return FakeDispatcher()

    monkeypatch.setattr(
        polling_module,
        "build_dispatcher",
        fake_build_dispatcher,
    )
    monkeypatch.setattr(polling_module, "RedisStorage", FakeRedisStorage)
    monkeypatch.setattr(polling_module, "Redis", FakeRedis)

    await polling_module.run_polling()

    assert fake_container.closed is True
    assert calls[0] == ("redis_client", settings.REDIS_SETTINGS.REDIS_URL)
    assert ("redis_storage", settings.REDIS_SETTINGS.REDIS_URL) in calls
    assert ("delete_webhook", False) in calls
    assert ("set_my_commands", list(polling_module.BOT_COMMANDS)) in calls
    assert (
        "start_polling",
        ["message", "callback_query", "pre_checkout_query"],
    ) in calls
    assert ("redis_storage_close", None) in calls
    assert ("redis_close", None) in calls
    assert ("payment_retry_queue", "RedisPaymentRetryQueue") in calls
    assert any(item[0] == "redis_lock_eval" for item in calls)


def test_bot_main_entrypoint(monkeypatch) -> None:
    import adapters.bot.__main__ as bot_main

    run_mock = AsyncMock()
    monkeypatch.setattr(bot_main, "run_polling", run_mock)
    bot_main.main()
    run_mock.assert_awaited_once()


def test_texts_escape_and_domain_error_mapping() -> None:
    assert "&lt;Alice&gt;" in uk.start_text("<Alice>")
    assert "Поповнення балансу" in uk.buy_menu_text()
    assert uk.buy_menu_empty_text()
    user = User(id=uuid7(), first_name="Alice", telegram_id=7777)
    assert "Username: —" in uk.profile_text(user)
    payment = Payment(
        id=uuid7(),
        user_id=user.id,
        credits=10,
        stars_amount=10,
        payload="payload",
        status=PaymentStatus.PENDING,
        created_at=datetime(2026, 1, 2, 3, 4, tzinfo=UTC),
    )
    history = uk.payments_history_text([payment])
    assert "2026-01-02 03:04" in history
    assert "очікує оплати" in history
    assert "—" in uk.payments_history_text(
        [
            Payment(
                id=uuid7(),
                user_id=user.id,
                credits=1,
                stars_amount=1,
                payload="payload",
                created_at=None,
            )
        ]
    )
    assert uk.payments_empty_text()
    assert uk.pre_checkout_error_text()
    assert uk.fallback_text()
    assert uk.generic_error_text()
    assert uk.invalid_payment_text()
    assert uk.payment_cancelled_text()
    assert uk.help_text()
    assert uk.ask_first_name_text()
    assert uk.invalid_first_name_text()
    assert uk.first_name_updated_text("<Alice>")
    assert uk.main_menu_text()
    assert "заблоковано" in uk.domain_error_text(AccountBlockedError())
    assert "неоплачений" in uk.domain_error_text(PendingInvoiceExistsError())
    assert "створити рахунок" in uk.domain_error_text(PaymentProviderError())
    assert "Некоректні дані" in uk.domain_error_text(ValidationError("f", "m"))
    assert "Не вдалося" in uk.domain_error_text(ConflictError())


async def test_middleware_user_context_edge_cases() -> None:
    events: list[TelegramObject] = []
    services, user_service, _payment_service, _wallet_service = make_fake_services()

    async def handler(event: TelegramObject, data: dict[str, Any]) -> str:
        events.append(event)
        assert "user" not in data or data["user"].first_name == "Alice"
        return "handled"

    middleware = UserContextMiddleware()
    dummy = cast(TelegramObject, object())
    assert await middleware(handler, dummy, {}) == "handled"
    assert await middleware(handler, dummy, {"services": services}) == "handled"

    bot_session = FakeBotSession()
    bot = build_bot("123456:TEST", session=bot_session)
    bot_user_update = message_update(bot, 9001, "hi")
    bot_user = bot_user_update.message.from_user  # type: ignore[union-attr]
    assert bot_user is not None
    bot_data = {
        "event_from_user": bot_user.model_copy(update={"is_bot": True}),
        "services": services,
    }
    assert await middleware(handler, dummy, bot_data) == "handled"
    assert user_service.ensure_bot_user.await_count == 0

    successful_update = successful_payment_update(bot, 7777, "payload")
    successful_message = successful_update.message
    assert isinstance(successful_message, Message)
    await middleware(handler, successful_message, {"services": services})
    assert user_service.ensure_bot_user.await_count == 0
    await bot.session.close()


async def test_throttling_middleware_non_user_events() -> None:
    calls: list[tuple[TelegramObject, dict[str, Any]]] = []

    async def handler(event: TelegramObject, data: dict[str, Any]) -> str:
        calls.append((event, data))
        return "ok"

    middleware = ThrottlingMiddleware(10)
    dummy = cast(TelegramObject, object())
    assert await middleware(handler, dummy, {}) == "ok"
    assert len(calls) == 1


def test_pending_payment_keyboard_without_link() -> None:
    from adapters.bot.keyboards import pending_payment_keyboard

    keyboard = pending_payment_keyboard(None, "payment-1")
    assert len(keyboard.inline_keyboard) == 1
    button = keyboard.inline_keyboard[0][0]
    assert button.text == "Скасувати"
    assert button.callback_data == "cancel_pending:payment-1"


async def test_throttling_in_memory_cleanup(monkeypatch) -> None:
    import adapters.bot.middlewares.throttling as throttling_module

    timestamps = iter([100.0, 100.5, 161.0])
    monkeypatch.setattr(throttling_module, "monotonic", lambda: next(timestamps))
    middleware = ThrottlingMiddleware(10)
    assert await middleware._is_allowed(1) is True
    assert await middleware._is_allowed(2) is True
    assert set(middleware._last_action_at) == {1, 2}
    assert await middleware._is_allowed(1) is True
    assert set(middleware._last_action_at) == {1}


async def test_database_scope_is_closed_before_telegram_calls() -> None:
    from adapters.bot import build_bot, build_dispatcher
    from tests.support import FakeBotSession, make_fake_services, message_update

    services, _, _, _ = make_fake_services()
    active_scopes = 0

    class ScopeCheckingSession(FakeBotSession):
        async def make_request(self, bot, method, timeout=None):  # noqa: ASYNC109
            assert active_scopes == 0, f"DB scope open during {type(method).__name__}"
            return await super().make_request(bot, method, timeout)

    session = ScopeCheckingSession()
    bot = build_bot("123456:TEST", session=session)

    @asynccontextmanager
    async def services_scope():
        nonlocal active_scopes
        active_scopes += 1
        try:
            yield services
        finally:
            active_scopes -= 1

    dispatcher = build_dispatcher(services_scope, throttle_seconds=0)
    await dispatcher.feed_update(bot, message_update(bot, 7777, "/start"))
    await dispatcher.feed_update(bot, message_update(bot, 7777, "/wallet", update_id=2))
    await dispatcher.feed_update(bot, message_update(bot, 7777, "/buy", update_id=3))
    await bot.session.close()
