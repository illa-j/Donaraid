from uuid import UUID

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from adapters.api.main import API_PREFIX
from adapters.database.repositories import (
    TransactionRepository,
    WalletRepository,
)
from adapters.settings import settings
from tests.integrations.conftest import FakePaymentProvider


async def _create_invoice(
    client: httpx.AsyncClient,
    user_cookies: dict[str, str],
    credits: int = 100,
) -> tuple[dict, str]:
    response = await client.post(
        f"{API_PREFIX}/users/me/payments/stars",
        cookies=user_cookies,
        json={"credits": credits},
    )
    assert response.status_code == 201, response.text
    invoice = response.json()
    payment = await client.get(
        f"{API_PREFIX}/users/me/payments/{invoice['payment_id']}",
        cookies=user_cookies,
    )
    assert payment.status_code == 200
    return invoice, payment.json()["payload"]


def _pre_checkout(
    query_id: str,
    payload: str,
    *,
    currency: str = "XTR",
    total_amount: int = 100,
    telegram_id: int = 7777,
) -> dict:
    return {
        "pre_checkout_query": {
            "id": query_id,
            "from": {"id": telegram_id},
            "currency": currency,
            "total_amount": total_amount,
            "invoice_payload": payload,
        }
    }


def _successful_payment(
    payload: str,
    *,
    currency: str = "XTR",
    total_amount: int = 100,
    telegram_id: int = 7777,
    charge_id: str = "charge-1",
) -> dict:
    return {
        "message": {
            "from": {"id": telegram_id},
            "successful_payment": {
                "currency": currency,
                "total_amount": total_amount,
                "invoice_payload": payload,
                "telegram_payment_charge_id": charge_id,
                "provider_payment_charge_id": "provider-1",
            },
        }
    }


async def test_telegram_webhook_secret_token(
    client: httpx.AsyncClient,
    monkeypatch,
) -> None:
    monkeypatch.setattr(
        settings.TELEGRAM_SETTINGS,
        "TELEGRAM_WEBHOOK_SECRET",
        "s3cret",
    )
    unknown = {"update_id": 1}

    assert (
        await client.post(
            f"{API_PREFIX}/payments/telegram/webhook", json=unknown
        )
    ).status_code == 401
    assert (
        await client.post(
            f"{API_PREFIX}/payments/telegram/webhook",
            headers={"X-Telegram-Bot-Api-Secret-Token": "wrong"},
            json=unknown,
        )
    ).status_code == 401
    accepted = await client.post(
        f"{API_PREFIX}/payments/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "s3cret"},
        json=unknown,
    )
    assert accepted.status_code == 200
    assert accepted.json() == {"ok": True}


async def test_pre_checkout_validation_errors(
    client: httpx.AsyncClient,
    admin_cookies: dict[str, str],
    login_user,
    payment_provider: FakePaymentProvider,
) -> None:
    user_cookies, user_id = await login_user(2101, "Alice")
    _, payload = await _create_invoice(client, user_cookies)
    webhook = f"{API_PREFIX}/payments/telegram/webhook"

    cases = [
        (
            _pre_checkout("q-currency", payload, currency="USD"),
            "Unsupported currency",
        ),
        (
            _pre_checkout("q-unknown", "not-json"),
            "Unknown invoice",
        ),
        (
            _pre_checkout("q-payer", payload, telegram_id=9999),
            "This invoice belongs to another account",
        ),
        (
            _pre_checkout(
                "q-amount",
                payload,
                total_amount=99,
                telegram_id=2101,
            ),
            "Invoice amount mismatch",
        ),
    ]
    for body, expected in cases:
        response = await client.post(webhook, json=body)
        assert response.status_code == 200
        query_id = body["pre_checkout_query"]["id"]
        assert payment_provider.pre_checkout_answers[-1] == (
            query_id,
            False,
            expected,
        )

    payment_provider.bot_id_value = 999999
    wrong_bot = await client.post(
        webhook,
        json=_pre_checkout("q-bot", payload, telegram_id=2101),
    )
    assert wrong_bot.status_code == 200
    assert payment_provider.pre_checkout_answers[-1] == (
        "q-bot",
        False,
        "This invoice belongs to another bot",
    )
    payment_provider.bot_id_value = 123456

    blocked = await client.post(
        f"{API_PREFIX}/users/{user_id}/block", cookies=admin_cookies
    )
    assert blocked.status_code == 200
    blocked_checkout = await client.post(
        webhook,
        json=_pre_checkout("q-blocked", payload, telegram_id=2101),
    )
    assert blocked_checkout.status_code == 200
    assert payment_provider.pre_checkout_answers[-1] == (
        "q-blocked",
        False,
        "This account cannot make purchases",
    )

    second_cookies, _ = await login_user(2102, "Bob")
    second_invoice, second_payload = await _create_invoice(
        client, second_cookies
    )
    cancelled = await client.post(
        f"{API_PREFIX}/users/me/payments/"
        f"{second_invoice['payment_id']}/cancel",
        cookies=second_cookies,
    )
    assert cancelled.status_code == 204
    non_pending = await client.post(
        webhook, json=_pre_checkout("q-cancelled", second_payload)
    )
    assert non_pending.status_code == 200
    assert payment_provider.pre_checkout_answers[-1] == (
        "q-cancelled",
        False,
        "This invoice is no longer payable",
    )


async def test_successful_payment_rejects_invalid_updates(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    login_user,
    payment_provider: FakePaymentProvider,
) -> None:
    user_cookies, user_id = await login_user(2201, "Alice")
    invoice, payload = await _create_invoice(client, user_cookies)
    webhook = f"{API_PREFIX}/payments/telegram/webhook"

    invalid_updates = [
        _successful_payment(payload, currency="USD"),
        _successful_payment("not-json"),
        _successful_payment(payload, charge_id=""),
        _successful_payment(payload, total_amount=99),
        _successful_payment(payload, telegram_id=9999),
    ]
    for update in invalid_updates:
        response = await client.post(webhook, json=update)
        assert response.status_code == 200

    payment_provider.bot_id_value = 999999
    wrong_bot = await client.post(
        webhook,
        json=_successful_payment(payload, telegram_id=2201),
    )
    assert wrong_bot.status_code == 200
    payment_provider.bot_id_value = 123456

    wallet = await WalletRepository(db_session).get_by_user_id(
        UUID(user_id)
    )
    assert wallet is not None
    assert wallet.balance == 0
    payment = await client.get(
        f"{API_PREFIX}/users/me/payments/{invoice['payment_id']}",
        cookies=user_cookies,
    )
    assert payment.json()["status"] == "pending"

    paid = await client.post(
        webhook,
        json=_successful_payment(payload, telegram_id=2201),
    )
    assert paid.status_code == 200
    wallet = await WalletRepository(db_session).get_by_user_id(
        UUID(user_id)
    )
    assert wallet is not None
    assert wallet.balance == 100

    second_charge = await client.post(
        webhook,
        json=_successful_payment(
            payload, charge_id="charge-2", telegram_id=2201
        ),
    )
    assert second_charge.status_code == 200
    wallet_after = await WalletRepository(db_session).get_by_user_id(
        UUID(user_id)
    )
    assert wallet_after is not None
    assert wallet_after.balance == 100
    transactions = await TransactionRepository(db_session).list_by_payment(
        UUID(invoice["payment_id"])
    )
    assert len(transactions) == 1


async def test_successful_payment_recreates_missing_wallet(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    login_user,
) -> None:
    user_cookies, user_id = await login_user(2301, "Alice")
    _, payload = await _create_invoice(client, user_cookies)
    wallets = WalletRepository(db_session)
    wallet = await wallets.get_by_user_id(UUID(user_id))
    assert wallet is not None
    assert await wallets.delete(wallet.id) is True
    await db_session.commit()

    paid = await client.post(
        f"{API_PREFIX}/payments/telegram/webhook",
        json=_successful_payment(payload, telegram_id=2301),
    )
    assert paid.status_code == 200
    recreated = await wallets.get_by_user_id(UUID(user_id))
    assert recreated is not None
    assert recreated.balance == 100


async def test_invoice_provider_failure_rolls_back_payment(
    client: httpx.AsyncClient,
    login_user,
    payment_provider: FakePaymentProvider,
) -> None:
    user_cookies, _ = await login_user(2401, "Alice")
    payment_provider.invoice_error = RuntimeError("provider down")
    failed = await client.post(
        f"{API_PREFIX}/users/me/payments/stars",
        cookies=user_cookies,
        json={"credits": 100},
    )
    assert failed.status_code == 502
    listing = await client.get(
        f"{API_PREFIX}/users/me/payments", cookies=user_cookies
    )
    assert listing.json() == []

    payment_provider.invoice_error = None
    retried = await client.post(
        f"{API_PREFIX}/users/me/payments/stars",
        cookies=user_cookies,
        json={"credits": 100},
    )
    assert retried.status_code == 201


async def test_user_cannot_access_another_users_payment(
    client: httpx.AsyncClient,
    login_user,
) -> None:
    alice_cookies, _ = await login_user(2501, "Alice")
    bob_cookies, _ = await login_user(2502, "Bob")
    invoice, _ = await _create_invoice(client, alice_cookies)
    payment_id = invoice["payment_id"]

    assert (
        await client.get(
            f"{API_PREFIX}/users/me/payments/{payment_id}",
            cookies=bob_cookies,
        )
    ).status_code == 404
    assert (
        await client.post(
            f"{API_PREFIX}/users/me/payments/{payment_id}/cancel",
            cookies=bob_cookies,
        )
    ).status_code == 404
    bob_listing = await client.get(
        f"{API_PREFIX}/users/me/payments", cookies=bob_cookies
    )
    assert bob_listing.status_code == 200
    assert bob_listing.json() == []
