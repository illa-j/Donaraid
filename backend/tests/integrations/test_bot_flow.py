from uuid import UUID

from aiogram.types import InlineKeyboardMarkup

from adapters.bot.callbacks import (
    BuyCreditsCallback,
    CancelPendingCallback,
    MenuCallback,
    ProfileCallback,
)
from adapters.database import DatabaseManager
from adapters.database.repositories import (
    PaymentRepository,
    TransactionRepository,
    UserRepository,
    WalletRepository,
)
from domain.enums import PaymentStatus, TransactionType
from tests.integrations.conftest import FakePaymentProvider
from tests.support import (
    BotTestRuntime,
    callback_answers,
    callback_update,
    message_update,
    pre_checkout_answers,
    pre_checkout_update,
    sent_messages,
    successful_payment_update,
)


async def _start_bot_user(
    runtime: BotTestRuntime,
    user_id: int,
    *,
    update_id: int = 1,
    first_name: str = "Alice",
) -> None:
    await runtime.feed(
        message_update(
            runtime.bot,
            user_id,
            "/start",
            update_id=update_id,
            first_name=first_name,
        )
    )


async def _create_bot_invoice(
    runtime: BotTestRuntime,
    user_id: int,
    *,
    credits: int = 100,
    update_id: int = 10,
) -> None:
    await runtime.feed(
        callback_update(
            runtime.bot,
            user_id,
            BuyCreditsCallback(credits=credits).pack(),
            update_id=update_id,
        )
    )


async def test_bot_start_registers_user_and_reuses_account(
    bot_runtime: BotTestRuntime,
    db: DatabaseManager,
    login_user,
) -> None:
    users = UserRepository(db)
    wallets = WalletRepository(db)

    await _start_bot_user(bot_runtime, 3101, first_name="Alice")
    user = await users.find_by_telegram_id(3101)
    assert user is not None
    assert user.first_name == "Alice"
    wallet = await wallets.get_by_user_id(user.id)
    assert wallet is not None
    assert wallet.balance == 0
    first_messages = sent_messages(bot_runtime.session)
    assert len(first_messages) == 1
    assert first_messages[0].text is not None
    assert "Alice" in first_messages[0].text
    assert first_messages[0].reply_markup is not None

    await _start_bot_user(bot_runtime, 3101, update_id=2, first_name="Alice")
    same_user = await users.find_by_telegram_id(3101)
    assert same_user is not None
    assert same_user.id == user.id
    assert len(sent_messages(bot_runtime.session)) == 2

    _, web_user_id = await login_user(3102, "Web Alice")
    await _start_bot_user(bot_runtime, 3102, update_id=3, first_name="Web Alice")
    linked = await users.find_by_telegram_id(3102)
    assert linked is not None
    assert str(linked.id) == web_user_id


async def test_bot_blocked_user_is_rejected(
    bot_runtime: BotTestRuntime,
    db: DatabaseManager,
) -> None:
    users = UserRepository(db)
    await _start_bot_user(bot_runtime, 3105)
    user = await users.find_by_telegram_id(3105)
    assert user is not None
    await users.set_blocked(user.id, True)
    await db.commit()
    bot_runtime.session.requests.clear()

    await _start_bot_user(bot_runtime, 3105, update_id=2)
    messages = sent_messages(bot_runtime.session)
    assert len(messages) == 1
    assert messages[0].text is not None
    assert "заблоковано" in messages[0].text


async def test_bot_buy_menu_invoice_pending_and_cancel(
    bot_runtime: BotTestRuntime,
    db: DatabaseManager,
    payment_provider: FakePaymentProvider,
) -> None:
    users = UserRepository(db)
    payments = PaymentRepository(db)
    await _start_bot_user(bot_runtime, 3201, first_name="Bob")
    user = await users.find_by_telegram_id(3201)
    assert user is not None
    bot_runtime.session.requests.clear()

    await bot_runtime.feed(
        callback_update(
            bot_runtime.bot,
            3201,
            MenuCallback(action="buy").pack(),
            update_id=2,
        )
    )
    menu_message = sent_messages(bot_runtime.session)[-1]
    assert menu_message.text is not None
    assert "Поповнення балансу" in menu_message.text
    assert callback_answers(bot_runtime.session)[-1].callback_query_id

    await _create_bot_invoice(bot_runtime, 3201, credits=100, update_id=3)
    assert len(payment_provider.invoice_calls) == 1
    assert payment_provider.invoice_calls[0]["stars"] == 100
    created = sent_messages(bot_runtime.session)[-1]
    assert created.text is not None
    assert "100" in created.text
    assert isinstance(created.reply_markup, InlineKeyboardMarkup)
    buttons = created.reply_markup.inline_keyboard
    assert any(
        button.url == "https://t.me/invoice/1" for row in buttons for button in row
    )
    payment = await payments.find_pending_by_user(user.id)
    assert payment is not None
    assert payment.status is PaymentStatus.PENDING
    assert payment.credits == 100
    assert payment.telegram_payment_charge_id is None

    await _create_bot_invoice(bot_runtime, 3201, credits=50, update_id=4)
    assert len(payment_provider.invoice_calls) == 1
    pending_message = sent_messages(bot_runtime.session)[-1]
    assert pending_message.text is not None
    assert "неоплачений рахунок" in pending_message.text
    assert isinstance(pending_message.reply_markup, InlineKeyboardMarkup)
    callback_data_values = [
        button.callback_data
        for row in pending_message.reply_markup.inline_keyboard
        for button in row
        if button.callback_data
    ]
    assert CancelPendingCallback(payment_id=str(payment.id)).pack() in (
        callback_data_values
    )

    await bot_runtime.feed(
        callback_update(
            bot_runtime.bot,
            3201,
            CancelPendingCallback(payment_id=str(payment.id)).pack(),
            update_id=5,
        )
    )
    cancelled = await payments.get_by_id(payment.id)
    assert cancelled is not None
    assert cancelled.status is PaymentStatus.CANCELLED
    assert sent_messages(bot_runtime.session)[-1].text is not None
    assert "скасовано" in sent_messages(bot_runtime.session)[-1].text


async def test_bot_pre_checkout_validation_errors(
    bot_runtime: BotTestRuntime,
    db: DatabaseManager,
    login_user,
    admin_cookies: dict[str, str],
    client,
    payment_provider: FakePaymentProvider,
) -> None:
    await _start_bot_user(bot_runtime, 3301)
    await _create_bot_invoice(bot_runtime, 3301, update_id=2)
    user = await UserRepository(db).find_by_telegram_id(3301)
    assert user is not None
    payment = await PaymentRepository(db).find_pending_by_user(user.id)
    assert payment is not None
    payload = payment.payload
    bot_runtime.session.requests.clear()

    cases = [
        (3301, payload, 100, "USD", "Unsupported currency"),
        (3301, "not-json", 100, "XTR", "Unknown invoice"),
        (9999, payload, 100, "XTR", "This invoice belongs to another account"),
        (3301, payload, 99, "XTR", "Invoice amount mismatch"),
    ]
    for index, (telegram_id, invoice_payload, amount, currency, expected) in enumerate(
        cases
    ):
        await bot_runtime.feed(
            pre_checkout_update(
                bot_runtime.bot,
                telegram_id,
                f"q-{index}",
                invoice_payload,
                update_id=20 + index,
                total_amount=amount,
                currency=currency,
            )
        )
        answer = pre_checkout_answers(bot_runtime.session)[-1]
        assert answer.ok is False
        assert answer.error_message == expected

    await bot_runtime.feed(
        pre_checkout_update(
            bot_runtime.bot,
            3301,
            "q-ok",
            payload,
            update_id=30,
        )
    )
    ok_answer = pre_checkout_answers(bot_runtime.session)[-1]
    assert ok_answer.ok is True
    assert ok_answer.error_message is None

    blocked_response = await client.post(
        f"/api/v1/users/{user.id}/block", cookies=admin_cookies
    )
    assert blocked_response.status_code == 200
    await bot_runtime.feed(
        pre_checkout_update(
            bot_runtime.bot,
            3301,
            "q-blocked",
            payload,
            update_id=31,
        )
    )
    blocked_answer = pre_checkout_answers(bot_runtime.session)[-1]
    assert blocked_answer.ok is False
    assert blocked_answer.error_message == "This account cannot make purchases"

    second_cookies, _ = await login_user(3302, "Bob")
    response = await client.post(
        "/api/v1/users/me/payments/stars",
        cookies=second_cookies,
        json={"credits": 50},
    )
    assert response.status_code == 201, response.text
    second_payment = await PaymentRepository(db).get_by_id(
        UUID(response.json()["payment_id"])
    )
    assert second_payment is not None
    cancelled = await client.post(
        f"/api/v1/users/me/payments/{second_payment.id}/cancel",
        cookies=second_cookies,
    )
    assert cancelled.status_code == 204
    await bot_runtime.feed(
        pre_checkout_update(
            bot_runtime.bot,
            3302,
            "q-cancelled",
            second_payment.payload,
            update_id=32,
            total_amount=50,
        )
    )
    cancelled_answer = pre_checkout_answers(bot_runtime.session)[-1]
    assert cancelled_answer.ok is False
    assert cancelled_answer.error_message == "This invoice is no longer payable"
    assert payment_provider.bot_id == 123456


async def test_bot_successful_payment_credits_once(
    bot_runtime: BotTestRuntime,
    db: DatabaseManager,
) -> None:
    await _start_bot_user(bot_runtime, 3401)
    await _create_bot_invoice(bot_runtime, 3401, update_id=2)
    user = await UserRepository(db).find_by_telegram_id(3401)
    assert user is not None
    payment = await PaymentRepository(db).find_pending_by_user(user.id)
    assert payment is not None
    payload = payment.payload
    bot_runtime.session.requests.clear()

    invalid_updates = [
        successful_payment_update(
            bot_runtime.bot, 3401, payload, currency="USD", update_id=10
        ),
        successful_payment_update(bot_runtime.bot, 3401, "not-json", update_id=11),
        successful_payment_update(
            bot_runtime.bot, 3401, payload, charge_id="", update_id=12
        ),
        successful_payment_update(
            bot_runtime.bot, 3401, payload, total_amount=99, update_id=13
        ),
        successful_payment_update(
            bot_runtime.bot,
            9999,
            payload,
            charge_id="charge-wrong-payer",
            update_id=14,
        ),
    ]
    for update in invalid_updates:
        await bot_runtime.feed(update)

    wallet = await WalletRepository(db).get_by_user_id(user.id)
    assert wallet is not None
    assert wallet.balance == 0
    payment_after_invalid = await PaymentRepository(db).get_by_id(payment.id)
    assert payment_after_invalid is not None
    assert payment_after_invalid.status is PaymentStatus.PENDING

    valid_update = successful_payment_update(
        bot_runtime.bot,
        3401,
        payload,
        charge_id="charge-1",
        update_id=20,
    )
    await bot_runtime.feed(valid_update)
    wallet = await WalletRepository(db).get_by_user_id(user.id)
    assert wallet is not None
    assert wallet.balance == 100
    completed = await PaymentRepository(db).get_by_id(payment.id)
    assert completed is not None
    assert completed.status is PaymentStatus.COMPLETED
    assert completed.telegram_payment_charge_id == "charge-1"
    transactions = await TransactionRepository(db).list_by_payment(payment.id)
    assert len(transactions) == 1
    assert transactions[0].type is TransactionType.TOP_UP
    assert transactions[0].amount == 100
    assert len(sent_messages(bot_runtime.session)) == 1
    assert sent_messages(bot_runtime.session)[0].text is not None
    assert "100" in sent_messages(bot_runtime.session)[0].text

    await bot_runtime.feed(
        successful_payment_update(
            bot_runtime.bot,
            3401,
            payload,
            charge_id="charge-1",
            update_id=21,
        )
    )
    assert len(sent_messages(bot_runtime.session)) == 1
    wallet_after_replay = await WalletRepository(db).get_by_user_id(user.id)
    assert wallet_after_replay is not None
    assert wallet_after_replay.balance == 100
    assert len(await TransactionRepository(db).list_by_payment(payment.id)) == 1


async def test_bot_payment_recreates_missing_wallet(
    bot_runtime: BotTestRuntime,
    db: DatabaseManager,
) -> None:
    await _start_bot_user(bot_runtime, 3501)
    await _create_bot_invoice(bot_runtime, 3501, update_id=2)
    user = await UserRepository(db).find_by_telegram_id(3501)
    assert user is not None
    payment = await PaymentRepository(db).find_pending_by_user(user.id)
    assert payment is not None
    wallets = WalletRepository(db)
    wallet = await wallets.get_by_user_id(user.id)
    assert wallet is not None
    assert await wallets.delete(wallet.id) is True
    await db.commit()

    await bot_runtime.feed(
        successful_payment_update(
            bot_runtime.bot,
            3501,
            payment.payload,
            update_id=10,
        )
    )
    recreated = await wallets.get_by_user_id(user.id)
    assert recreated is not None
    assert recreated.balance == 100


async def test_bot_wallet_payments_and_profile_flow(
    bot_runtime: BotTestRuntime,
    db: DatabaseManager,
) -> None:
    await _start_bot_user(bot_runtime, 3601, first_name="Alice")
    await _create_bot_invoice(bot_runtime, 3601, update_id=2)
    user = await UserRepository(db).find_by_telegram_id(3601)
    assert user is not None
    payment = await PaymentRepository(db).find_pending_by_user(user.id)
    assert payment is not None
    await bot_runtime.feed(
        successful_payment_update(bot_runtime.bot, 3601, payment.payload, update_id=3)
    )
    bot_runtime.session.requests.clear()

    await bot_runtime.feed(
        callback_update(
            bot_runtime.bot,
            3601,
            MenuCallback(action="wallet").pack(),
            update_id=4,
        )
    )
    wallet_text = sent_messages(bot_runtime.session)[-1].text
    assert wallet_text is not None
    assert "100" in wallet_text

    await bot_runtime.feed(
        callback_update(
            bot_runtime.bot,
            3601,
            MenuCallback(action="payments").pack(),
            update_id=5,
        )
    )
    history_text = sent_messages(bot_runtime.session)[-1].text
    assert history_text is not None
    assert "100" in history_text

    await bot_runtime.feed(
        callback_update(
            bot_runtime.bot,
            3601,
            MenuCallback(action="profile").pack(),
            update_id=6,
        )
    )
    profile_text = sent_messages(bot_runtime.session)[-1].text
    assert profile_text is not None
    assert "Alice" in profile_text

    await bot_runtime.feed(
        callback_update(
            bot_runtime.bot,
            3601,
            ProfileCallback(action="edit_name").pack(),
            update_id=7,
        )
    )
    assert "Введіть нове ім'я" in (sent_messages(bot_runtime.session)[-1].text or "")
    await bot_runtime.feed(
        message_update(bot_runtime.bot, 3601, "New Alice", update_id=8)
    )
    updated = await UserRepository(db).find_by_telegram_id(3601)
    assert updated is not None
    assert updated.first_name == "New Alice"
    assert "Ім'я оновлено" in (sent_messages(bot_runtime.session)[-1].text or "")

    await bot_runtime.feed(
        callback_update(
            bot_runtime.bot,
            3601,
            ProfileCallback(action="edit_name").pack(),
            update_id=9,
        )
    )
    await bot_runtime.feed(
        message_update(bot_runtime.bot, 3601, "x" * 256, update_id=10)
    )
    assert "від 1 до 255" in (sent_messages(bot_runtime.session)[-1].text or "")
    await bot_runtime.feed(
        message_update(bot_runtime.bot, 3601, "/cancel", update_id=11)
    )
    assert sent_messages(bot_runtime.session)[-1].text is not None
