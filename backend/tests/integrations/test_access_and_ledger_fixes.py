import asyncio
from uuid import UUID, uuid7

import httpx
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from adapters.api.main import API_PREFIX
from adapters.container import build_payment_service
from adapters.database import DatabaseManager
from adapters.database.repositories import (
    PaymentRepository,
    TransactionRepository,
    UserRepository,
    WalletRepository,
)
from domain.entities import StarsInvoice, User
from domain.enums import PaymentStatus, TransactionType
from domain.exceptions import PendingInvoiceExistsError
from tests.integrations.conftest import FakePaymentProvider


async def test_user_generation_fields_are_service_owned(
    client: httpx.AsyncClient,
    login_user,
) -> None:
    cookies, user_id = await login_user(8801, "Alice")
    base_payload = {"type": "character", "prompt": "Hero"}

    created = await client.post(
        f"{API_PREFIX}/users/me/generations",
        cookies=cookies,
        json=base_payload,
    )
    assert created.status_code == 201, created.text
    generation = created.json()
    assert generation["user_id"] == user_id
    assert generation["status"] == "pending"
    assert generation["credits_spent"] == 0
    assert isinstance(generation["seed"], int)
    assert generation["seed"] >= 0
    assert generation["runpod_job_id"] is None
    assert generation["runpod_endpoint_id"] is None
    assert generation["error"] is None
    assert generation["completed_at"] is None

    second = await client.post(
        f"{API_PREFIX}/users/me/generations",
        cookies=cookies,
        json=base_payload,
    )
    assert second.status_code == 201
    assert second.json()["seed"] != generation["seed"]

    forbidden_fields: dict[str, object] = {
        "status": "completed",
        "credits_spent": 999999,
        "runpod_job_id": "job-1",
        "runpod_endpoint_id": "endpoint-1",
        "seed": 123,
        "error": "boom",
        "completed_at": "2026-01-01T00:00:00Z",
        "user_id": user_id,
    }
    for field, value in forbidden_fields.items():
        response = await client.post(
            f"{API_PREFIX}/users/me/generations",
            cookies=cookies,
            json={**base_payload, field: value},
        )
        assert response.status_code == 422, (field, response.text)

        patch = await client.patch(
            f"{API_PREFIX}/users/me/generations/{generation['id']}",
            cookies=cookies,
            json={field: value},
        )
        assert patch.status_code == 422, (field, patch.text)

    patch_type = await client.patch(
        f"{API_PREFIX}/users/me/generations/{generation['id']}",
        cookies=cookies,
        json={"type": "animation"},
    )
    assert patch_type.status_code == 422

    updated = await client.patch(
        f"{API_PREFIX}/users/me/generations/{generation['id']}",
        cookies=cookies,
        json={"prompt": "Updated prompt"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["prompt"] == "Updated prompt"
    assert updated.json()["status"] == "pending"
    assert updated.json()["credits_spent"] == 0
    assert updated.json()["seed"] == generation["seed"]


async def test_user_routes_reject_internal_fields(
    client: httpx.AsyncClient,
    login_user,
    create_character,
    create_animation,
    create_live_setup,
) -> None:
    cookies, user_id = await login_user(8802, "Alice")
    character = await create_character(cookies, name="Hero")
    animation = await create_animation(cookies, character["id"])
    channel, overlay, trigger = await create_live_setup(cookies, character["id"])
    other_character = await create_character(cookies, name="Other")

    token_create = await client.post(
        f"{API_PREFIX}/users/me/overlays",
        cookies=cookies,
        json={"character_id": character["id"], "token": "a" * 32},
    )
    assert token_create.status_code == 422

    checks = [
        ("overlays", overlay["id"], {"token": "b" * 32}),
        ("overlays", overlay["id"], {"character_id": other_character["id"]}),
        ("stream-sessions", None, {"status": "live"}),
        ("stream-sessions", None, {"external_stream_id": "stream-1"}),
        ("stream-sessions", None, {"platform": "youtube_live"}),
        ("stream-sessions", None, {"started_at": "2026-01-01T00:00:00Z"}),
        (
            "animations",
            animation["id"],
            {"character_id": other_character["id"]},
        ),
        ("characters", character["id"], {"user_id": user_id}),
        ("collections", None, {"user_id": user_id}),
        ("live-channels", channel["id"], {"user_id": user_id}),
        ("live-channels", channel["id"], {"connected_at": "2026-01-01T00:00:00Z"}),
        ("live-triggers", trigger["id"], {"user_id": user_id}),
    ]

    session_create = await client.post(
        f"{API_PREFIX}/users/me/stream-sessions",
        cookies=cookies,
        json={
            "channel_id": channel["id"],
            "overlay_id": overlay["id"],
            "character_id": character["id"],
            "platform": "tiktok_live",
            "status": "live",
        },
    )
    assert session_create.status_code == 422
    session_response = await client.post(
        f"{API_PREFIX}/users/me/stream-sessions",
        cookies=cookies,
        json={
            "channel_id": channel["id"],
            "overlay_id": overlay["id"],
            "character_id": character["id"],
            "platform": "tiktok_live",
            "title": "Stream",
        },
    )
    assert session_response.status_code == 201, session_response.text
    session_id = session_response.json()["id"]
    collection_response = await client.post(
        f"{API_PREFIX}/users/me/collections",
        cookies=cookies,
        json={"name": "Favorites"},
    )
    assert collection_response.status_code == 201
    collection_id = collection_response.json()["id"]

    for resource, record_id, payload in checks:
        if resource == "stream-sessions" and record_id is None:
            record_id = session_id
        if resource == "collections" and record_id is None:
            record_id = collection_id
        response = await client.patch(
            f"{API_PREFIX}/users/me/{resource}/{record_id}",
            cookies=cookies,
            json=payload,
        )
        assert response.status_code == 422, (resource, payload, response.text)


async def test_financial_collections_are_read_only_and_adjustments_are_ledgered(
    client: httpx.AsyncClient,
    db: DatabaseManager,
    create_admin,
    login_admin,
    login_user,
) -> None:
    owner = await create_admin()
    admin_cookies = await login_admin()
    user_cookies, user_id = await login_user(8803, "Alice")
    record_id = str(uuid7())

    for resource in ("wallets", "transactions", "payments"):
        base = f"{API_PREFIX}/{resource}"
        assert (
            await client.post(base, cookies=admin_cookies, json={})
        ).status_code == 405
        assert (
            await client.patch(
                f"{base}/{record_id}",
                cookies=admin_cookies,
                json={},
            )
        ).status_code == 405
        assert (
            await client.delete(f"{base}/{record_id}", cookies=admin_cookies)
        ).status_code == 405

    adjusted = await client.post(
        f"{API_PREFIX}/wallets/{user_id}/adjustments",
        cookies=admin_cookies,
        json={"amount": 100, "reason": "Goodwill"},
    )
    assert adjusted.status_code == 200, adjusted.text
    assert adjusted.json()["balance"] == 100

    wallet_repo = WalletRepository(db)
    transaction_repo = TransactionRepository(db)
    transactions = await transaction_repo.list_by_user(UUID(user_id))
    assert len(transactions) == 1
    assert transactions[0].type is TransactionType.ADJUSTMENT
    assert transactions[0].amount == 100
    assert transactions[0].balance_after == 100
    assert transactions[0].description is not None
    assert "Goodwill" in transactions[0].description
    assert str(owner.id) in transactions[0].description

    debited = await client.post(
        f"{API_PREFIX}/wallets/{user_id}/adjustments",
        cookies=admin_cookies,
        json={"amount": -35, "reason": "Correction"},
    )
    assert debited.status_code == 200, debited.text
    assert debited.json()["balance"] == 65

    transactions = await transaction_repo.list_by_user(UUID(user_id))
    assert len(transactions) == 2
    assert transactions[0].amount == -35
    assert transactions[0].balance_after == 65

    for payload in (
        {"amount": 0, "reason": "zero"},
        {"amount": 10, "reason": "   "},
        {"amount": 2**63, "reason": "too large"},
        {"amount": -(2**63), "reason": "too small"},
    ):
        invalid = await client.post(
            f"{API_PREFIX}/wallets/{user_id}/adjustments",
            cookies=admin_cookies,
            json=payload,
        )
        assert invalid.status_code == 422, (payload, invalid.text)

    overdraw = await client.post(
        f"{API_PREFIX}/wallets/{user_id}/adjustments",
        cookies=admin_cookies,
        json={"amount": -1000, "reason": "Too much"},
    )
    assert overdraw.status_code == 400
    assert (await wallet_repo.get_by_user_id(UUID(user_id))).balance == 65  # type: ignore[union-attr]
    assert len(await transaction_repo.list_by_user(UUID(user_id))) == 2

    missing = await client.post(
        f"{API_PREFIX}/wallets/{uuid7()}/adjustments",
        cookies=admin_cookies,
        json={"amount": 10, "reason": "Missing"},
    )
    assert missing.status_code == 404

    await create_admin(username="staff", is_owner=False)
    staff_cookies = await login_admin(username="staff", password="StrongPass1")
    forbidden = await client.post(
        f"{API_PREFIX}/wallets/{user_id}/adjustments",
        cookies=staff_cookies,
        json={"amount": 10, "reason": "No permission"},
    )
    assert forbidden.status_code == 403

    user_attempt = await client.post(
        f"{API_PREFIX}/wallets/{user_id}/adjustments",
        cookies=user_cookies,
        json={"amount": 10, "reason": "Not admin"},
    )
    assert user_attempt.status_code == 401

    final_wallet = await wallet_repo.get_by_user_id(UUID(user_id))
    assert final_wallet is not None
    final_transactions = await transaction_repo.list_by_user(UUID(user_id))
    assert sum(item.amount for item in final_transactions) == final_wallet.balance


async def test_reconciliation_credits_missed_stars_payment(
    client: httpx.AsyncClient,
    db: DatabaseManager,
    payment_provider,
    login_user,
) -> None:
    from adapters.container import build_payment_service
    from domain.entities import StarsTransaction

    cookies, user_id = await login_user(8804, "Alice")
    invoice_response = await client.post(
        f"{API_PREFIX}/users/me/payments/stars",
        cookies=cookies,
        json={"credits": 100},
    )
    assert invoice_response.status_code == 201, invoice_response.text
    payment_id = UUID(invoice_response.json()["payment_id"])
    payment = await PaymentRepository(db).get_by_id(payment_id)
    assert payment is not None

    payment_provider.star_transactions = [
        StarsTransaction(
            id="recon-charge-1",
            amount=100,
            invoice_payload=payment.payload,
            payer_telegram_id=8804,
        )
    ]
    service = build_payment_service(db, payment_provider)
    assert await service.reconcile_stars_payments() == 1

    completed = await PaymentRepository(db).get_by_id(payment_id)
    assert completed is not None
    assert completed.status is PaymentStatus.COMPLETED
    assert completed.telegram_payment_charge_id == "recon-charge-1"
    wallet = await WalletRepository(db).get_by_user_id(UUID(user_id))
    assert wallet is not None
    assert wallet.balance == 100
    transactions = await TransactionRepository(db).list_by_payment(payment_id)
    assert len(transactions) == 1
    assert transactions[0].type is TransactionType.TOP_UP

    assert await service.reconcile_stars_payments() == 0
    wallet_after_replay = await WalletRepository(db).get_by_user_id(UUID(user_id))
    assert wallet_after_replay is not None
    assert wallet_after_replay.balance == 100


class SlowInvoiceProvider(FakePaymentProvider):
    async def create_invoice_link(
        self,
        *,
        title: str,
        description: str,
        payload: str,
        stars: int,
    ) -> str:
        await asyncio.sleep(0.05)
        return await super().create_invoice_link(
            title=title,
            description=description,
            payload=payload,
            stars=stars,
        )


async def test_parallel_pending_invoices_are_blocked_by_database(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    user = User(id=uuid7(), first_name="Race", telegram_id=8899)
    async with session_factory() as setup_session:
        await UserRepository(DatabaseManager(setup_session)).create(user)
        await setup_session.commit()

    try:
        first_session = session_factory()
        second_session = session_factory()
        try:
            provider = SlowInvoiceProvider()
            first_service = build_payment_service(
                DatabaseManager(first_session),
                provider,
            )
            second_service = build_payment_service(
                DatabaseManager(second_session),
                provider,
            )
            first_task = asyncio.create_task(
                first_service.create_stars_invoice(
                    user, 100, title="Credits", description="100 credits"
                )
            )
            await asyncio.sleep(0.01)
            second_task = asyncio.create_task(
                second_service.create_stars_invoice(
                    user, 50, title="Credits", description="50 credits"
                )
            )
            results = await asyncio.gather(
                first_task,
                second_task,
                return_exceptions=True,
            )
            invoices = [item for item in results if isinstance(item, StarsInvoice)]
            conflicts = [
                item for item in results if isinstance(item, PendingInvoiceExistsError)
            ]
            assert len(invoices) == 1, results
            assert len(conflicts) == 1, results
            assert len(provider.invoice_calls) == 1
            payments = await PaymentRepository(
                DatabaseManager(first_session)
            ).list_by_user(user.id)
            assert len(payments) == 1
            assert payments[0].status is PaymentStatus.PENDING
        finally:
            await first_session.close()
            await second_session.close()
    finally:
        async with session_factory() as cleanup_session:
            await UserRepository(DatabaseManager(cleanup_session)).delete(user.id)
            await cleanup_session.commit()
