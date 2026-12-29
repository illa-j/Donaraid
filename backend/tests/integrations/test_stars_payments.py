from collections.abc import AsyncIterator
from typing import Any
from uuid import uuid7

import httpx
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from adapters.api.dependencies import (
    get_google_verifier,
    get_payment_provider,
    get_telegram_verifier,
)
from adapters.api.main import API_PREFIX, create_app
from adapters.database.database_session import get_async_db
from adapters.database.repositories import (
    AdminRepository,
    TransactionRepository,
    UserRepository,
    WalletRepository,
)
from domain.entities import (
    Admin,
    GoogleAccountData,
    TelegramUserData,
)
from domain.enums import PaymentStatus, TransactionType
from ports.services import (
    GoogleAuthVerifierInterface,
    PaymentProviderInterface,
    TelegramAuthVerifierInterface,
)


class FakeTelegramVerifier(TelegramAuthVerifierInterface):
    async def verify(self, payload: dict) -> TelegramUserData:
        return TelegramUserData(
            telegram_id=int(payload["id"]),
            first_name=str(payload.get("first_name") or "Telegram User"),
            username=payload.get("username"),
            last_name=payload.get("last_name"),
            language_code=payload.get("language_code"),
            photo_url=payload.get("photo_url"),
        )


class FakeGoogleVerifier(GoogleAuthVerifierInterface):
    async def verify(self, credential: str) -> GoogleAccountData:
        return GoogleAccountData(
            sub=credential,
            email=f"{credential}@example.com",
            email_verified=True,
            given_name="Google",
            family_name="User",
        )


class FakePaymentProvider(PaymentProviderInterface):
    def __init__(self) -> None:
        self.invoice_calls: list[dict[str, Any]] = []
        self.pre_checkout_answers: list[tuple[str, bool, str | None]] = []

    @property
    def bot_id(self) -> int | None:
        return 123456

    async def create_invoice_link(
        self,
        *,
        title: str,
        description: str,
        payload: str,
        stars: int,
    ) -> str:
        self.invoice_calls.append(
            {
                "title": title,
                "description": description,
                "payload": payload,
                "stars": stars,
            }
        )
        return f"https://t.me/invoice/{len(self.invoice_calls)}"

    async def answer_pre_checkout_query(
        self,
        query_id: str,
        *,
        ok: bool,
        error_message: str | None = None,
    ) -> bool:
        self.pre_checkout_answers.append((query_id, ok, error_message))
        return True

    async def close(self) -> None:
        return None


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture(loop_scope="session")
def payment_provider() -> FakePaymentProvider:
    return FakePaymentProvider()


@pytest_asyncio.fixture(loop_scope="session")
async def app(
    db_session: AsyncSession,
    payment_provider: FakePaymentProvider,
) -> FastAPI:
    app = create_app()

    async def override_get_async_db() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_async_db] = override_get_async_db
    app.dependency_overrides[get_telegram_verifier] = lambda: FakeTelegramVerifier()
    app.dependency_overrides[get_google_verifier] = lambda: FakeGoogleVerifier()
    app.dependency_overrides[get_payment_provider] = lambda: payment_provider
    return app


@pytest_asyncio.fixture(loop_scope="session")
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://test"
    ) as client:
        yield client


async def _admin_headers(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> dict[str, str]:
    await AdminRepository(db_session).create(
        Admin(
            id=uuid7(),
            username="root",
            password="StrongPass1",
            is_owner=True,
        )
    )
    response = await client.post(
        f"{API_PREFIX}/admins/login",
        json={"username": "root", "password": "StrongPass1"},
    )
    return _auth(response.json()["access_token"])


async def _user_headers(
    client: httpx.AsyncClient,
    admin_headers: dict[str, str],
    telegram_id: int = 7777,
) -> tuple[dict[str, str], str]:
    created = await client.post(
        f"{API_PREFIX}/users",
        headers=admin_headers,
        json={"first_name": "Alice", "telegram_id": telegram_id},
    )
    assert created.status_code == 201, created.text
    login = await client.post(
        f"{API_PREFIX}/users/auth/telegram",
        json={
            "id": telegram_id,
            "first_name": "Alice",
            "auth_date": 0,
            "hash": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        },
    )
    assert login.status_code == 200, login.text
    return _auth(login.json()["access_token"]), created.json()["id"]


async def test_stars_invoice_webhook_and_credit(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    payment_provider: FakePaymentProvider,
) -> None:
    admin_headers = await _admin_headers(client, db_session)
    user_headers, user_id = await _user_headers(client, admin_headers)

    invoice_response = await client.post(
        f"{API_PREFIX}/users/me/payments/stars",
        headers=user_headers,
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
        headers=user_headers,
        json={"credits": 50},
    )
    assert duplicate.status_code == 409

    invalid_credits = await client.post(
        f"{API_PREFIX}/users/me/payments/stars",
        headers=user_headers,
        json={"credits": 0},
    )
    assert invalid_credits.status_code == 422

    listing = await client.get(
        f"{API_PREFIX}/users/me/payments", headers=user_headers
    )
    assert listing.status_code == 200
    assert [item["id"] for item in listing.json()] == [payment_id]

    payment_response = await client.get(
        f"{API_PREFIX}/users/me/payments/{payment_id}",
        headers=user_headers,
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
        headers=user_headers,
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
        headers=user_headers,
        json={"credits": 50},
    )
    assert second_invoice.status_code == 201
    second_id = second_invoice.json()["payment_id"]
    cancelled = await client.post(
        f"{API_PREFIX}/users/me/payments/{second_id}/cancel",
        headers=user_headers,
    )
    assert cancelled.status_code == 204
    cancelled_payment = await client.get(
        f"{API_PREFIX}/users/me/payments/{second_id}",
        headers=user_headers,
    )
    assert cancelled_payment.json()["status"] == "cancelled"
    cancel_again = await client.post(
        f"{API_PREFIX}/users/me/payments/{second_id}/cancel",
        headers=user_headers,
    )
    assert cancel_again.status_code == 409

    filtered = await client.get(
        f"{API_PREFIX}/users/me/payments",
        headers=user_headers,
        params={"status": PaymentStatus.COMPLETED.value},
    )
    assert filtered.status_code == 200
    assert [item["id"] for item in filtered.json()] == [payment_id]
