from unittest.mock import AsyncMock
from uuid import uuid7

from aiogram.types import InlineKeyboardMarkup

from adapters.bot.callbacks import (
    BuyCreditsCallback,
    CancelPendingCallback,
    MenuCallback,
)
from adapters.bot.texts import uk
from adapters.settings import settings
from domain.entities import Payment, PaymentCompleted, User, Wallet
from domain.enums import PaymentStatus
from domain.exceptions import (
    AccountBlockedError,
    ConflictError,
    DatabaseError,
    NotFoundError,
    PaymentNotFoundError,
    PaymentProviderError,
    PendingInvoiceExistsError,
)
from tests.support import (
    BotTestRuntime,
    FakePaymentRetryQueue,
    build_test_runtime,
    callback_answers,
    callback_update,
    make_fake_services,
    message_update,
    pre_checkout_answers,
    pre_checkout_update,
    sent_messages,
    successful_payment_update,
)


def _setup() -> tuple[BotTestRuntime, AsyncMock, AsyncMock, AsyncMock]:
    services, user_service, payment_service, wallet_service = make_fake_services()
    return (
        build_test_runtime(services),
        user_service,
        payment_service,
        wallet_service,
    )


async def test_common_commands_callbacks_and_fallback() -> None:
    runtime, user_service, _payment_service, _wallet_service = _setup()
    user = user_service.ensure_bot_user.return_value

    await runtime.feed(message_update(runtime.bot, 7777, "/help", update_id=1))
    assert "Допомога" in (sent_messages(runtime.session)[-1].text or "")

    await runtime.feed(message_update(runtime.bot, 7777, "/cancel", update_id=2))
    assert sent_messages(runtime.session)[-1].text == uk.main_menu_text()

    await runtime.feed(message_update(runtime.bot, 7777, "hello", update_id=3))
    assert sent_messages(runtime.session)[-1].text == uk.fallback_text()

    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            MenuCallback(action="help").pack(),
            update_id=4,
        )
    )
    assert "Допомога" in (sent_messages(runtime.session)[-1].text or "")

    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            MenuCallback(action="menu").pack(),
            update_id=5,
        )
    )
    assert sent_messages(runtime.session)[-1].text == uk.main_menu_text()

    await runtime.feed(callback_update(runtime.bot, 7777, "unknown", update_id=6))
    assert sent_messages(runtime.session)[-1].text == uk.fallback_text()
    assert len(callback_answers(runtime.session)) == 3
    assert user.first_name == "Alice"

    await runtime.feed(message_update(runtime.bot, 7777, "/wallet", update_id=7))
    assert "Баланс" in (sent_messages(runtime.session)[-1].text or "")


async def test_buy_menu_empty_and_inaccessible_callback(
    monkeypatch,
) -> None:
    runtime, user_service, payment_service, _wallet_service = _setup()
    monkeypatch.setattr(
        settings.TELEGRAM_BOT_SETTINGS,
        "TELEGRAM_BOT_CREDIT_PACKAGES",
        "0,invalid,100",
    )
    payment_service.max_credits = 50
    await runtime.feed(message_update(runtime.bot, 7777, "/buy", update_id=1))
    assert sent_messages(runtime.session)[-1].text == uk.buy_menu_empty_text()

    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            MenuCallback(action="buy").pack(),
            update_id=2,
            include_message=False,
        )
    )
    assert sent_messages(runtime.session)[-1].text == uk.buy_menu_empty_text()

    monkeypatch.setattr(
        settings.TELEGRAM_BOT_SETTINGS,
        "TELEGRAM_BOT_CREDIT_PACKAGES",
        "10,50",
    )
    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            MenuCallback(action="buy").pack(),
            update_id=3,
            include_message=False,
        )
    )
    menu = sent_messages(runtime.session)[-1]
    assert menu.text == uk.buy_menu_text()
    assert isinstance(menu.reply_markup, InlineKeyboardMarkup)
    assert user_service.ensure_bot_user.await_count == 3


async def test_buy_credits_pending_missing_and_domain_errors() -> None:
    runtime, _user_service, payment_service, _wallet_service = _setup()
    payment_service.create_stars_invoice.side_effect = PendingInvoiceExistsError()
    payment_service.get_pending_invoice.return_value = None

    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            BuyCreditsCallback(credits=100).pack(),
            update_id=1,
        )
    )
    assert "неоплачений рахунок" in (sent_messages(runtime.session)[-1].text or "")

    pending = Payment(
        id=uuid7(),
        user_id=uuid7(),
        credits=100,
        stars_amount=100,
        payload="payload",
        payment_link="https://t.me/invoice/9",
    )
    payment_service.get_pending_invoice.return_value = pending
    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            BuyCreditsCallback(credits=100).pack(),
            update_id=2,
        )
    )
    pending_message = sent_messages(runtime.session)[-1]
    assert "неоплачений рахунок" in (pending_message.text or "")
    assert isinstance(pending_message.reply_markup, InlineKeyboardMarkup)

    pending.payment_link = None
    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            BuyCreditsCallback(credits=100).pack(),
            update_id=20,
        )
    )
    no_link_message = sent_messages(runtime.session)[-1]
    assert isinstance(no_link_message.reply_markup, InlineKeyboardMarkup)
    assert len(no_link_message.reply_markup.inline_keyboard) == 1

    payment_service.create_stars_invoice.side_effect = PaymentProviderError()
    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            BuyCreditsCallback(credits=100).pack(),
            update_id=3,
        )
    )
    assert "Не вдалося створити рахунок" in (
        sent_messages(runtime.session)[-1].text or ""
    )


async def test_cancel_wallet_payments_and_precheckout_errors(caplog) -> None:
    runtime, _user_service, payment_service, wallet_service = _setup()

    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            CancelPendingCallback(payment_id="not-a-uuid").pack(),
            update_id=1,
        )
    )
    assert sent_messages(runtime.session)[-1].text == uk.invalid_payment_text()

    payment_service.cancel_pending.side_effect = PaymentNotFoundError()
    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            CancelPendingCallback(payment_id=str(uuid7())).pack(),
            update_id=2,
        )
    )
    assert "Не вдалося виконати операцію" in (
        sent_messages(runtime.session)[-1].text or ""
    )

    wallet_service.get_for_user.side_effect = NotFoundError()
    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            MenuCallback(action="wallet").pack(),
            update_id=3,
        )
    )
    assert "Не вдалося виконати операцію" in (
        sent_messages(runtime.session)[-1].text or ""
    )

    payment_service.list_user_payments.return_value = [
        Payment(
            id=uuid7(),
            user_id=uuid7(),
            credits=10,
            stars_amount=10,
            payload="payload",
            status=PaymentStatus.PENDING,
            created_at=None,
        )
    ]
    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            MenuCallback(action="payments").pack(),
            update_id=4,
        )
    )
    history = sent_messages(runtime.session)[-1].text or ""
    assert "—" in history
    assert "очікує оплати" in history

    payment_service.list_user_payments.return_value = []
    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            MenuCallback(action="payments").pack(),
            update_id=5,
        )
    )
    assert sent_messages(runtime.session)[-1].text == uk.payments_empty_text()

    payment_service.validate_pre_checkout.side_effect = RuntimeError("boom")
    await runtime.feed(
        pre_checkout_update(
            runtime.bot,
            7777,
            "q-error",
            "payload",
            update_id=6,
        )
    )
    answer = pre_checkout_answers(runtime.session)[-1]
    assert answer.ok is False
    assert answer.error_message == uk.pre_checkout_error_text()
    assert any(
        "Failed to validate Stars pre-checkout" in record.message
        for record in caplog.records
    )


async def test_callback_helper_falls_back_to_bot_message() -> None:
    runtime, _user_service, _payment_service, wallet_service = _setup()
    wallet_service.get_for_user.return_value = Wallet(
        id=uuid7(), user_id=uuid7(), balance=42
    )
    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            MenuCallback(action="wallet").pack(),
            update_id=1,
            include_message=False,
        )
    )
    assert "42" in (sent_messages(runtime.session)[-1].text or "")


async def test_payments_callback_handles_domain_error() -> None:
    runtime, _user_service, payment_service, _wallet_service = _setup()
    payment_service.list_user_payments.side_effect = DatabaseError("db down")
    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            MenuCallback(action="payments").pack(),
            update_id=1,
        )
    )
    assert sent_messages(runtime.session)[-1].text == uk.domain_error_text(
        DatabaseError("db down")
    )


async def test_errors_middleware_survives_failed_callback_answer() -> None:
    runtime, user_service, _payment_service, _wallet_service = _setup()
    user_service.ensure_bot_user.side_effect = RuntimeError("boom")
    runtime.session.callback_answer_error = RuntimeError("query too old")
    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            MenuCallback(action="menu").pack(),
            update_id=1,
        )
    )
    assert sent_messages(runtime.session)[-1].text == uk.generic_error_text()


async def test_pending_lookup_error_and_wallet_command_error() -> None:
    runtime, _user_service, payment_service, wallet_service = _setup()
    payment_service.create_stars_invoice.side_effect = PendingInvoiceExistsError()
    payment_service.get_pending_invoice.side_effect = DatabaseError("db down")
    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            BuyCreditsCallback(credits=100).pack(),
            update_id=1,
        )
    )
    assert sent_messages(runtime.session)[-1].text == uk.domain_error_text(
        DatabaseError("db down")
    )

    wallet_service.get_for_user.side_effect = NotFoundError()
    await runtime.feed(message_update(runtime.bot, 7777, "/wallet", update_id=2))
    assert sent_messages(runtime.session)[-1].text == uk.domain_error_text(
        NotFoundError()
    )


async def test_profile_validation_and_domain_error() -> None:
    runtime, user_service, _payment_service, _wallet_service = _setup()
    user = User(
        id=uuid7(),
        first_name="Alice",
        telegram_id=7777,
        username=None,
    )
    user_service.ensure_bot_user.return_value = user

    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            MenuCallback(action="profile").pack(),
            update_id=1,
        )
    )
    assert "Username: —" in (sent_messages(runtime.session)[-1].text or "")

    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            "profile:edit_name",
            update_id=2,
        )
    )
    await runtime.feed(message_update(runtime.bot, 7777, "   ", update_id=3))
    assert sent_messages(runtime.session)[-1].text == uk.invalid_first_name_text()

    user_service.update_profile.side_effect = ConflictError("conflict")
    await runtime.feed(message_update(runtime.bot, 7777, "New", update_id=4))
    assert "Не вдалося виконати операцію" in (
        sent_messages(runtime.session)[-1].text or ""
    )


async def test_errors_middleware_generic_domain_and_callback_without_message() -> None:
    runtime, user_service, _payment_service, _wallet_service = _setup()
    user_service.ensure_bot_user.side_effect = RuntimeError("boom")
    await runtime.feed(message_update(runtime.bot, 7777, "/start", update_id=1))
    assert sent_messages(runtime.session)[-1].text == uk.generic_error_text()

    user_service.ensure_bot_user.side_effect = AccountBlockedError()
    runtime.session.requests.clear()
    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            MenuCallback(action="menu").pack(),
            update_id=2,
        )
    )
    assert "заблоковано" in (sent_messages(runtime.session)[-1].text or "")
    assert callback_answers(runtime.session)

    runtime.session.requests.clear()
    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            MenuCallback(action="menu").pack(),
            update_id=3,
            include_message=False,
        )
    )
    assert "заблоковано" in (sent_messages(runtime.session)[-1].text or "")
    assert callback_answers(runtime.session)


async def test_throttling_and_successful_payment_exemption() -> None:
    services, user_service, payment_service, _wallet_service = make_fake_services()
    payment_service.handle_successful_payment.return_value = None
    runtime = build_test_runtime(services, throttle_seconds=60)

    await runtime.feed(message_update(runtime.bot, 7777, "/start", update_id=1))
    assert len(sent_messages(runtime.session)) == 1

    await runtime.feed(message_update(runtime.bot, 7777, "/help", update_id=2))
    assert len(sent_messages(runtime.session)) == 1

    await runtime.feed(
        callback_update(
            runtime.bot,
            7777,
            MenuCallback(action="menu").pack(),
            update_id=3,
        )
    )
    assert len(sent_messages(runtime.session)) == 1
    assert callback_answers(runtime.session)[-1].text == "Зачекайте секунду…"

    await runtime.feed(
        successful_payment_update(
            runtime.bot,
            7777,
            "payload",
            update_id=4,
        )
    )
    assert payment_service.handle_successful_payment.await_count == 1
    assert user_service.ensure_bot_user.await_count == 1


async def test_successful_payment_handler_ignores_message_without_payment(
    monkeypatch,
) -> None:
    runtime, _user_service, payment_service, _wallet_service = _setup()
    update = message_update(runtime.bot, 7777, "text", update_id=1)
    message = update.message
    assert message is not None
    from adapters.bot.handlers.payments import successful_payment_message

    await successful_payment_message(message, payment_service, runtime.bot)
    payment_service.handle_successful_payment.assert_not_awaited()


async def test_successful_payment_retries_transient_database_error(
    monkeypatch,
) -> None:
    services, _, payment_service, _ = make_fake_services()
    queue = FakePaymentRetryQueue()
    runtime = build_test_runtime(services, payment_retry_queue=queue)
    monkeypatch.setattr(
        settings.TELEGRAM_BOT_SETTINGS,
        "TELEGRAM_BOT_PAYMENT_RETRY_ATTEMPTS",
        2,
    )
    monkeypatch.setattr(
        settings.TELEGRAM_BOT_SETTINGS,
        "TELEGRAM_BOT_PAYMENT_RETRY_BASE_DELAY_SECONDS",
        0.01,
    )
    payment_service.handle_successful_payment.side_effect = [
        DatabaseError("temporary database outage"),
        PaymentCompleted(
            payment_id=uuid7(),
            user_id=uuid7(),
            credits=100,
            balance=100,
            telegram_id=7777,
        ),
    ]
    await runtime.feed(
        successful_payment_update(
            runtime.bot,
            7777,
            "payload",
            update_id=1,
            charge_id="charge-retry",
        )
    )
    assert payment_service.handle_successful_payment.await_count == 2
    assert queue.pending == {}
    assert queue.acknowledged == ["charge-retry"]
    assert "Нараховано кредитів" in (sent_messages(runtime.session)[-1].text or "")


async def test_successful_payment_failure_keeps_queue_entry(
    monkeypatch,
) -> None:
    services, _, payment_service, _ = make_fake_services()
    queue = FakePaymentRetryQueue()
    runtime = build_test_runtime(services, payment_retry_queue=queue)
    monkeypatch.setattr(
        settings.TELEGRAM_BOT_SETTINGS,
        "TELEGRAM_BOT_PAYMENT_RETRY_ATTEMPTS",
        1,
    )
    payment_service.handle_successful_payment.side_effect = DatabaseError("db down")

    await runtime.feed(
        successful_payment_update(
            runtime.bot,
            7777,
            "payload",
            update_id=1,
            charge_id="charge-queued",
        )
    )
    assert payment_service.handle_successful_payment.await_count == 1
    assert list(queue.pending) == ["charge-queued"]
    assert queue.acknowledged == []

    payment_service.handle_successful_payment.side_effect = RuntimeError("bug")
    await runtime.feed(
        successful_payment_update(
            runtime.bot,
            7777,
            "payload",
            update_id=2,
            charge_id="charge-nonretry",
        )
    )
    assert payment_service.handle_successful_payment.await_count == 2
    assert "charge-nonretry" in queue.pending
    assert "charge-nonretry" not in queue.acknowledged


async def test_successful_payment_queue_errors_do_not_block_credit(
    monkeypatch,
) -> None:
    services, _, payment_service, _ = make_fake_services()
    queue = FakePaymentRetryQueue()
    queue.enqueue_error = RuntimeError("redis enqueue failed")
    queue.acknowledge_error = RuntimeError("redis ack failed")
    runtime = build_test_runtime(services, payment_retry_queue=queue)
    payment_service.handle_successful_payment.return_value = PaymentCompleted(
        payment_id=uuid7(),
        user_id=uuid7(),
        credits=100,
        balance=100,
        telegram_id=7777,
    )
    await runtime.feed(
        successful_payment_update(
            runtime.bot,
            7777,
            "payload",
            update_id=1,
            charge_id="charge-queue-error",
        )
    )
    assert payment_service.handle_successful_payment.await_count == 1
    assert queue.pending == {}
    assert "Нараховано кредитів" in (sent_messages(runtime.session)[-1].text or "")

    queue.enqueue_error = None
    queue.acknowledge_error = None
    payment_service.handle_successful_payment.return_value = None
    await runtime.feed(
        successful_payment_update(
            runtime.bot,
            7777,
            "payload",
            update_id=2,
            charge_id="charge-replay",
        )
    )
    assert queue.pending == {}
    assert queue.acknowledged == ["charge-replay"]
