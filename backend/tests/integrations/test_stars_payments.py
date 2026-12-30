import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from adapters.api.main import API_PREFIX
from adapters.database.repositories import (
    TransactionRepository,
    WalletRepository,
)
from domain.enums import PaymentStatus, TransactionType
from tests.integrations.conftest import FakePaymentProvider


async def test_stars_invoice_webhook_and_credit(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    payment_provider: FakePaymentProvider,
    login_user,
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

    listing = await client.get(
        f"{API_PREFIX}/users/me/payments", cookies=user_cookies
    )
    assert listing.status_code == 200
    assert [item["id"] for item in listing.json()] == [payment_id]

    payment_response = await client.get(
        f"{API_PREFIX}/users/me/payments/{payment_id}",
        cookies=user_cookies,
    )
    assert payment_response.status_code == 200
    payload = payment_response.json()["payload"]
    assert payment_response.json()["status"] == "pending"

    wrong_amount = await client.post(
        f"{API_PREFIX}/payments/telegram/webhook",
        json={
            "pre_checkout_query": {
                "id": "q-wrong",
                "from": {"id": 7777},
                "currency": "XTR",
                "total_amount": 99,
                "invoice_payload": payload,
            }
        },
    )
    assert wrong_amount.status_code == 200
    assert payment_provider.pre_checkout_answers[-1] == (
        "q-wrong",
        False,
        "Invoice amount mismatch",
    )

    valid_checkout = await client.post(
        f"{API_PREFIX}/payments/telegram/webhook",
        json={
            "pre_checkout_query": {
                "id": "q-ok",
                "from": {"id": 7777},
                "currency": "XTR",
                "total_amount": 100,
                "invoice_payload": payload,
            }
        },
    )
    assert valid_checkout.status_code == 200
    assert payment_provider.pre_checkout_answers[-1] == ("q-ok", True, None)

    successful_update = {
        "message": {
            "from": {"id": 7777},
            "successful_payment": {
                "currency": "XTR",
                "total_amount": 100,
                "invoice_payload": payload,
                "telegram_payment_charge_id": "charge-1",
                "provider_payment_charge_id": "provider-1",
            },
        }
    }
    paid = await client.post(
        f"{API_PREFIX}/payments/telegram/webhook",
        json=successful_update,
    )
    assert paid.status_code == 200

    wallet = await WalletRepository(db_session).get_by_user_id(user_id)
    assert wallet is not None
    assert wallet.balance == 100
    completed = await client.get(
        f"{API_PREFIX}/users/me/payments/{payment_id}",
        cookies=user_cookies,
    )
    assert completed.json()["status"] == "completed"
    assert completed.json()["telegram_payment_charge_id"] == "charge-1"
    transactions = await TransactionRepository(db_session).list_by_payment(
        payment_id
    )
    assert len(transactions) == 1
    assert transactions[0].type is TransactionType.TOP_UP
    assert transactions[0].amount == 100
    assert transactions[0].balance_after == 100

    replay = await client.post(
        f"{API_PREFIX}/payments/telegram/webhook",
        json=successful_update,
    )
    assert replay.status_code == 200
    wallet_after_replay = await WalletRepository(db_session).get_by_user_id(
        user_id
    )
    assert wallet_after_replay is not None
    assert wallet_after_replay.balance == 100
    assert (
        len(
            await TransactionRepository(db_session).list_by_payment(payment_id)
        )
        == 1
    )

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
