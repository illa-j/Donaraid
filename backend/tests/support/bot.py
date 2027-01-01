# ruff: noqa: ASYNC109
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid7

from aiogram import Bot, Dispatcher
from aiogram.client.session.base import BaseSession
from aiogram.methods import (
    AnswerCallbackQuery,
    AnswerPreCheckoutQuery,
    DeleteWebhook,
    SendMessage,
    SetMyCommands,
    TelegramMethod,
)
from aiogram.methods.base import TelegramType
from aiogram.types import Chat, Message, Update

from adapters.bot import build_bot, build_dispatcher
from adapters.bot.container import BotServices
from domain.entities import StarsPaymentResult, User, Wallet
from ports.services import (
    PaymentResultQueueInterface,
    PaymentServiceInterface,
    UserServiceInterface,
    WalletServiceInterface,
)


class FakeBotSession(BaseSession):
    def __init__(self) -> None:
        super().__init__()
        self.requests: list[TelegramMethod[Any]] = []
        self._message_id = 1000
        self.closed = False
        self.callback_answer_error: Exception | None = None

    async def close(self) -> None:
        self.closed = True

    async def stream_content(
        self,
        url: str,
        headers: dict[str, Any] | None = None,
        timeout: int = 30,
        chunk_size: int = 65536,
        raise_for_status: bool = True,
    ) -> AsyncGenerator[bytes]:
        yield b""

    async def make_request(
        self,
        bot: Bot,
        method: TelegramMethod[TelegramType],
        timeout: int | None = None,
    ) -> TelegramType:
        self.requests.append(method)
        if isinstance(method, SendMessage):
            self._message_id += 1
            return cast(
                TelegramType,
                Message(
                    message_id=self._message_id,
                    date=datetime.now(UTC),
                    chat=Chat(
                        id=method.chat_id if isinstance(method.chat_id, int) else 0,
                        type="private",
                    ),
                    text=method.text if isinstance(method.text, str) else None,
                ),
            )
        if isinstance(method, AnswerCallbackQuery):
            if self.callback_answer_error is not None:
                raise self.callback_answer_error
            return cast(TelegramType, True)
        if isinstance(
            method,
            (AnswerPreCheckoutQuery, DeleteWebhook, SetMyCommands),
        ):
            return cast(TelegramType, True)
        return cast(TelegramType, True)


def sent_messages(session: FakeBotSession) -> list[SendMessage]:
    return [m for m in session.requests if isinstance(m, SendMessage)]


def callback_answers(session: FakeBotSession) -> list[AnswerCallbackQuery]:
    return [m for m in session.requests if isinstance(m, AnswerCallbackQuery)]


def pre_checkout_answers(session: FakeBotSession) -> list[AnswerPreCheckoutQuery]:
    return [m for m in session.requests if isinstance(m, AnswerPreCheckoutQuery)]


def _telegram_user(
    user_id: int,
    *,
    first_name: str = "Alice",
    username: str | None = "alice",
) -> dict[str, Any]:
    user: dict[str, Any] = {
        "id": user_id,
        "is_bot": False,
        "first_name": first_name,
    }
    if username is not None:
        user["username"] = username
    return user


def message_update(
    bot: Bot,
    user_id: int,
    text: str,
    *,
    update_id: int = 1,
    first_name: str = "Alice",
    username: str | None = "alice",
) -> Update:
    now = int(datetime.now(UTC).timestamp())
    return Update.model_validate(
        {
            "update_id": update_id,
            "message": {
                "message_id": update_id,
                "date": now,
                "chat": {"id": user_id, "type": "private"},
                "from": _telegram_user(
                    user_id, first_name=first_name, username=username
                ),
                "text": text,
            },
        },
        context={"bot": bot},
    )


def callback_update(
    bot: Bot,
    user_id: int,
    data: str,
    *,
    update_id: int = 1,
    first_name: str = "Alice",
    username: str | None = "alice",
    include_message: bool = True,
) -> Update:
    now = int(datetime.now(UTC).timestamp())
    callback: dict[str, Any] = {
        "id": f"callback-{update_id}",
        "from": _telegram_user(user_id, first_name=first_name, username=username),
        "chat_instance": "chat-instance",
        "data": data,
    }
    if include_message:
        callback["message"] = {
            "message_id": 500,
            "date": now,
            "chat": {"id": user_id, "type": "private"},
            "text": "menu",
        }
    return Update.model_validate(
        {"update_id": update_id, "callback_query": callback},
        context={"bot": bot},
    )


def pre_checkout_update(
    bot: Bot,
    user_id: int,
    query_id: str,
    payload: str,
    *,
    update_id: int = 1,
    total_amount: int = 100,
    currency: str = "XTR",
    first_name: str = "Alice",
) -> Update:
    return Update.model_validate(
        {
            "update_id": update_id,
            "pre_checkout_query": {
                "id": query_id,
                "from": _telegram_user(user_id, first_name=first_name),
                "currency": currency,
                "total_amount": total_amount,
                "invoice_payload": payload,
            },
        },
        context={"bot": bot},
    )


def successful_payment_update(
    bot: Bot,
    user_id: int,
    payload: str,
    *,
    update_id: int = 1,
    charge_id: str = "charge-1",
    provider_charge_id: str = "provider-1",
    total_amount: int = 100,
    currency: str = "XTR",
    first_name: str = "Alice",
) -> Update:
    now = int(datetime.now(UTC).timestamp())
    return Update.model_validate(
        {
            "update_id": update_id,
            "message": {
                "message_id": update_id,
                "date": now,
                "chat": {"id": user_id, "type": "private"},
                "from": _telegram_user(user_id, first_name=first_name),
                "successful_payment": {
                    "currency": currency,
                    "total_amount": total_amount,
                    "invoice_payload": payload,
                    "telegram_payment_charge_id": charge_id,
                    "provider_payment_charge_id": provider_charge_id,
                },
            },
        },
        context={"bot": bot},
    )


class FakePaymentRetryQueue(PaymentResultQueueInterface):
    def __init__(self) -> None:
        self.pending: dict[str, StarsPaymentResult] = {}
        self.acknowledged: list[str] = []
        self.enqueue_error: Exception | None = None
        self.acknowledge_error: Exception | None = None
        self.pending_error: Exception | None = None

    async def enqueue(self, result: StarsPaymentResult) -> None:
        if self.enqueue_error is not None:
            raise self.enqueue_error
        self.pending[result.telegram_payment_charge_id] = result

    async def list_pending(self, limit: int = 100) -> list[StarsPaymentResult]:
        if self.pending_error is not None:
            raise self.pending_error
        return list(self.pending.values())[:limit]

    async def acknowledge(self, telegram_payment_charge_id: str) -> None:
        if self.acknowledge_error is not None:
            raise self.acknowledge_error
        self.pending.pop(telegram_payment_charge_id, None)
        self.acknowledged.append(telegram_payment_charge_id)


@dataclass
class BotTestRuntime:
    bot: Bot
    dispatcher: Dispatcher
    session: FakeBotSession
    services: BotServices
    payment_retry_queue: FakePaymentRetryQueue | None = None

    async def feed(self, update: Update) -> object:
        return await self.dispatcher.feed_update(self.bot, update)


def make_fake_services() -> tuple[BotServices, AsyncMock, AsyncMock, AsyncMock]:
    user = User(id=uuid7(), first_name="Alice", telegram_id=7777)
    user_service = AsyncMock()
    user_service.ensure_bot_user.return_value = user
    payment_service = AsyncMock()
    payment_service.min_credits = 1
    payment_service.max_credits = 10_000
    payment_service.stars_for = MagicMock(side_effect=lambda credits: credits)
    payment_service.list_user_payments.return_value = []
    payment_service.reconcile_stars_payments.return_value = 0
    wallet_service = AsyncMock()
    wallet_service.get_for_user.return_value = Wallet(
        id=uuid7(), user_id=user.id, balance=0
    )
    services = BotServices(
        user_service=cast(UserServiceInterface, user_service),
        payment_service=cast(PaymentServiceInterface, payment_service),
        wallet_service=cast(WalletServiceInterface, wallet_service),
    )
    return services, user_service, payment_service, wallet_service


def build_test_runtime(
    services: BotServices,
    *,
    throttle_seconds: float = 0,
    payment_retry_queue: FakePaymentRetryQueue | None = None,
) -> BotTestRuntime:
    session = FakeBotSession()
    bot = build_bot("123456:TEST", session=session)

    @asynccontextmanager
    async def services_scope() -> AsyncGenerator[BotServices]:
        yield services

    dispatcher = build_dispatcher(
        services_scope,
        throttle_seconds=throttle_seconds,
        payment_retry_queue=payment_retry_queue,
    )
    return BotTestRuntime(
        bot=bot,
        dispatcher=dispatcher,
        session=session,
        services=services,
        payment_retry_queue=payment_retry_queue,
    )
