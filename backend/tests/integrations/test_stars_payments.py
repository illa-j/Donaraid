from contextlib import asynccontextmanager
from uuid import UUID

import httpx

from adapters.api.main import API_PREFIX
from adapters.bot.runtime import PaymentRecoveryWorker
from adapters.database import DatabaseManager
from adapters.database.repositories import (
    PaymentRepository,
    TransactionRepository,
    WalletRepository,
)
from adapters.settings import settings
from domain.enums import PaymentStatus, TransactionType
from domain.exceptions import DatabaseError
from tests.integrations.conftest import FakePaymentProvider
from tests.support import (
    BotTestRuntime,
    pre_checkout_answers,
    pre_checkout_update,
    sent_messages,
    successful_payment_update,
)


async def test_stars_invoice_bot_checkout_and_credit(
    client: httpx.AsyncClient,
    db: DatabaseManager,
    payment_provider: FakePaymentProvider,
    login_user,
    bot_runtime: BotTestRuntime,
) -> None:
    user_cookies, user_id = await login_user(7777, "Alice")

    invoice_response = await client.post(
        f"{API_PREFIX}/users/me/payments/stars",
        cookies=user_cookies,
        json={"credits": 100},
    )
    assert invoice_response.status_code == 201, invoice_response.text
    invoice = invoice_response.json()
    payment_id = invoice["payment_id"]
    assert invoice["stars"] == 100
    assert invoice["credits"] == 100
    assert invoice["invoice_link"] == "https://t.me/invoice/1"
    assert len(payment_provider.invoice_calls) == 1
    assert payment_provider.invoice_calls[0]["stars"] == 100

    duplicate = await client.post(
        f"{API_PREFIX}/users/me/payments/stars",
        cookies=user_cookies,
        json={"credits": 50},
    )
    assert duplicate.status_code == 409

    invalid_credits = await client.post(
        f"{API_PREFIX}/users/me/payments/stars",
        cookies=user_cookies,
        json={"credits": 0},
    )
    assert invalid_credits.status_code == 422

    listing = await client.get(f"{API_PREFIX}/users/me/payments", cookies=user_cookies)
    assert listing.status_code == 200
    assert [item["id"] for item in listing.json()] == [payment_id]

    payment_response = await client.get(
        f"{API_PREFIX}/users/me/payments/{payment_id}",
        cookies=user_cookies,
    )
    assert payment_response.status_code == 200
    payload = payment_response.json()["payload"]
    assert payment_response.json()["status"] == "pending"

    await bot_runtime.feed(
        pre_checkout_update(
            bot_runtime.bot,
            7777,
            "q-wrong",
            payload,
            total_amount=99,
        )
    )
    wrong_answer = pre_checkout_answers(bot_runtime.session)[-1]
    assert wrong_answer.ok is False
    assert wrong_answer.error_message == "Invoice amount mismatch"

    await bot_runtime.feed(pre_checkout_update(bot_runtime.bot, 7777, "q-ok", payload))
    ok_answer = pre_checkout_answers(bot_runtime.session)[-1]
    assert ok_answer.ok is True
    assert ok_answer.error_message is None
    assert payment_provider.pre_checkout_answers == []

    await bot_runtime.feed(
        successful_payment_update(
            bot_runtime.bot,
            7777,
            payload,
            charge_id="charge-1",
        )
    )
    assert len(sent_messages(bot_runtime.session)) == 1
    assert "Нараховано кредитів" in (sent_messages(bot_runtime.session)[0].text or "")

    wallet = await WalletRepository(db).get_by_user_id(user_id)
    assert wallet is not None
    assert wallet.balance == 100
    completed = await client.get(
        f"{API_PREFIX}/users/me/payments/{payment_id}",
        cookies=user_cookies,
    )
    assert completed.json()["status"] == "completed"
    assert completed.json()["telegram_payment_charge_id"] == "charge-1"
    transactions = await TransactionRepository(db).list_by_payment(payment_id)
    assert len(transactions) == 1
    assert transactions[0].type is TransactionType.TOP_UP
    assert transactions[0].amount == 100
    assert transactions[0].balance_after == 100

    await bot_runtime.feed(
        successful_payment_update(
            bot_runtime.bot,
            7777,
            payload,
            charge_id="charge-1",
        )
    )
    assert len(sent_messages(bot_runtime.session)) == 1
    wallet_after_replay = await WalletRepository(db).get_by_user_id(user_id)
    assert wallet_after_replay is not None
    assert wallet_after_replay.balance == 100
    assert len(await TransactionRepository(db).list_by_payment(payment_id)) == 1

    second_invoice = await client.post(
        f"{API_PREFIX}/users/me/payments/stars",
        cookies=user_cookies,
        json={"credits": 50},
    )
    assert second_invoice.status_code == 201
    second_id = second_invoice.json()["payment_id"]
    cancelled = await client.post(
        f"{API_PREFIX}/users/me/payments/{second_id}/cancel",
        cookies=user_cookies,
    )
    assert cancelled.status_code == 204
    cancelled_payment = await client.get(
        f"{API_PREFIX}/users/me/payments/{second_id}",
        cookies=user_cookies,
    )
    assert cancelled_payment.json()["status"] == "cancelled"
    cancel_again = await client.post(
        f"{API_PREFIX}/users/me/payments/{second_id}/cancel",
        cookies=user_cookies,
    )
    assert cancel_again.status_code == 409

    filtered = await client.get(
        f"{API_PREFIX}/users/me/payments",
        cookies=user_cookies,
        params={"status": PaymentStatus.COMPLETED.value},
    )
    assert filtered.status_code == 200
    assert [item["id"] for item in filtered.json()] == [payment_id]


async def test_bot_payment_failure_is_queued_and_recovered(
    client: httpx.AsyncClient,
    db: DatabaseManager,
    login_user,
    bot_runtime: BotTestRuntime,
    monkeypatch,
) -> None:
    cookies, user_id = await login_user(8810, "Alice")
    invoice_response = await client.post(
        f"{API_PREFIX}/users/me/payments/stars",
        cookies=cookies,
        json={"credits": 100},
    )
    assert invoice_response.status_code == 201, invoice_response.text
    payment = await PaymentRepository(db).get_by_id(
        UUID(invoice_response.json()["payment_id"])
    )
    assert payment is not None
    queue = bot_runtime.payment_retry_queue
    assert queue is not None

    monkeypatch.setattr(
        settings.TELEGRAM_BOT_SETTINGS,
        "TELEGRAM_BOT_PAYMENT_RETRY_ATTEMPTS",
        1,
    )
    monkeypatch.setattr(
        settings.TELEGRAM_BOT_SETTINGS,
        "TELEGRAM_BOT_PAYMENT_RETRY_BASE_DELAY_SECONDS",
        0,
    )
    original_credit = WalletRepository.credit

    async def failing_credit(self, *args, **kwargs):
        raise DatabaseError("simulated database outage")

    monkeypatch.setattr(WalletRepository, "credit", failing_credit)
    await bot_runtime.feed(
        successful_payment_update(
            bot_runtime.bot,
            8810,
            payment.payload,
            charge_id="charge-recover",
            total_amount=payment.stars_amount,
            update_id=50,
        )
    )

    assert "charge-recover" in queue.pending
    assert queue.acknowledged == []
    failed_payment = await PaymentRepository(db).get_by_id(payment.id)
    assert failed_payment is not None
    assert failed_payment.status is PaymentStatus.PENDING
    wallet = await WalletRepository(db).get_by_user_id(UUID(user_id))
    assert wallet is not None
    assert wallet.balance == 0
    assert await TransactionRepository(db).list_by_payment(payment.id) == []

    monkeypatch.setattr(WalletRepository, "credit", original_credit)
    services = bot_runtime.services

    @asynccontextmanager
    async def services_scope():
        yield services

    worker = PaymentRecoveryWorker(
        services_scope,
        queue,
        retry_interval_seconds=1,
        reconcile_interval_seconds=60,
    )
    assert await worker.process_retry_queue() == 1
    assert queue.pending == {}
    assert queue.acknowledged == ["charge-recover"]

    recovered = await PaymentRepository(db).get_by_id(payment.id)
    assert recovered is not None
    assert recovered.status is PaymentStatus.COMPLETED
    assert recovered.telegram_payment_charge_id == "charge-recover"
    recovered_wallet = await WalletRepository(db).get_by_user_id(UUID(user_id))
    assert recovered_wallet is not None
    assert recovered_wallet.balance == 100
    transactions = await TransactionRepository(db).list_by_payment(payment.id)
    assert len(transactions) == 1
    assert transactions[0].amount == 100
    assert transactions[0].balance_after == 100

    assert await worker.process_retry_queue() == 0
    assert (await WalletRepository(db).get_by_user_id(UUID(user_id))).balance == 100  # type: ignore[union-attr]
