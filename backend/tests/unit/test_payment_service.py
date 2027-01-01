from datetime import datetime
from decimal import Decimal
from typing import cast
from unittest.mock import AsyncMock
from uuid import UUID, uuid7

import pytest

from domain.entities import (
    Payment,
    StarsPaymentPayload,
    StarsPaymentResult,
    StarsTransaction,
    Transaction,
    User,
    Wallet,
)
from domain.enums import PaymentStatus, TransactionType
from domain.exceptions import (
    ConflictError,
    PaymentNotFoundError,
    PaymentNotPendingError,
    PaymentProviderError,
    PendingInvoiceExistsError,
    ValidationError,
)
from domain.services import PaymentService
from ports.repositories import (
    PaymentRepositoryInterface,
    UnitOfWorkInterface,
    UserRepositoryInterface,
    WalletRepositoryInterface,
)
from ports.services import PaymentProviderInterface


class FakePaymentRepository:
    def __init__(self) -> None:
        self.payments: dict[UUID, Payment] = {}
        self.create_error: Exception | None = None
        self.mark_failed_error: Exception | None = None
        self.attach_result = True
        self.reconcile_offset = 0

    async def create(self, payment: Payment) -> Payment:
        if self.create_error is not None:
            raise self.create_error
        self.payments[payment.id] = payment
        return payment

    async def update(self, payment: Payment, **fields: object) -> Payment:
        for key, value in fields.items():
            setattr(payment, key, value)
        return payment

    async def get_by_id(self, payment_id: UUID) -> Payment | None:
        return self.payments.get(payment_id)

    async def find_pending_by_user(self, user_id: UUID) -> Payment | None:
        return next(
            (
                payment
                for payment in self.payments.values()
                if payment.user_id == user_id
                and payment.status is PaymentStatus.PENDING
            ),
            None,
        )

    async def find_by_telegram_charge_id(self, charge_id: str) -> Payment | None:
        return next(
            (
                payment
                for payment in self.payments.values()
                if payment.telegram_payment_charge_id == charge_id
            ),
            None,
        )

    async def transition_status(
        self,
        payment_id: UUID,
        *,
        allowed_from: tuple[PaymentStatus, ...],
        to_status: PaymentStatus,
        **fields: object,
    ) -> bool:
        payment = self.payments.get(payment_id)
        if payment is None or payment.status not in allowed_from:
            return False
        payment.status = to_status
        for key, value in fields.items():
            setattr(payment, key, value)
        return True

    async def cancel_pending(self, payment_id: UUID) -> bool:
        return await self.transition_status(
            payment_id,
            allowed_from=(PaymentStatus.PENDING,),
            to_status=PaymentStatus.CANCELLED,
        )

    async def mark_failed(self, payment_id: UUID) -> bool:
        if self.mark_failed_error is not None:
            raise self.mark_failed_error
        return await self.transition_status(
            payment_id,
            allowed_from=(PaymentStatus.PENDING,),
            to_status=PaymentStatus.FAILED,
        )

    async def attach_invoice_link(self, payment_id: UUID, payment_link: str) -> bool:
        if not self.attach_result:
            return False
        payment = self.payments.get(payment_id)
        if (
            payment is None
            or payment.status is not PaymentStatus.PENDING
            or payment.payment_link is not None
        ):
            return False
        payment.payment_link = payment_link
        return True

    async def get_reconcile_offset(self) -> int:
        return self.reconcile_offset

    async def set_reconcile_offset(self, offset: int) -> None:
        self.reconcile_offset = offset

    async def list_stale_pending_invoices(
        self, created_before: datetime, limit: int = 100
    ) -> list[Payment]:
        return [
            payment
            for payment in self.payments.values()
            if payment.status is PaymentStatus.PENDING
            and payment.payment_link is None
            and payment.created_at is not None
            and payment.created_at < created_before
        ][:limit]

    async def list_by_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        status: PaymentStatus | None = None,
    ) -> list[Payment]:
        items = [
            payment
            for payment in self.payments.values()
            if payment.user_id == user_id
            and (status is None or payment.status is status)
        ]
        return items[skip : skip + limit]


class FakeUserRepository:
    def __init__(self, users: list[User]) -> None:
        self.users = {user.id: user for user in users}

    async def get_by_id(self, user_id: UUID) -> User | None:
        return self.users.get(user_id)


class FakeWalletRepository:
    def __init__(self) -> None:
        self.wallets: dict[UUID, Wallet] = {}
        self.credit_calls: list[tuple[UUID, int, dict[str, object]]] = []
        self.transactions: list[Transaction] = []
        self.credit_error: Exception | None = None

    async def get_by_user_id(self, user_id: UUID) -> Wallet | None:
        return self.wallets.get(user_id)

    async def create(self, wallet: Wallet) -> Wallet:
        self.wallets[wallet.user_id] = wallet
        return wallet

    async def credit(
        self,
        user_id: UUID,
        amount: int,
        *,
        type: TransactionType = TransactionType.TOP_UP,
        description: str | None = None,
        payment_id: UUID | None = None,
        generation_id: UUID | None = None,
    ) -> Transaction:
        if self.credit_error is not None:
            raise self.credit_error
        wallet = self.wallets[user_id]
        wallet.balance += amount
        self.credit_calls.append((user_id, amount, {"type": type}))
        transaction = Transaction(
            id=uuid7(),
            wallet_id=wallet.id,
            type=type,
            amount=amount,
            balance_after=wallet.balance,
            description=description,
            payment_id=payment_id,
            generation_id=generation_id,
        )
        self.transactions.append(transaction)
        return transaction


class FakeProvider:
    def __init__(self) -> None:
        self.bot_id = 123456
        self.error: Exception | None = None
        self.calls: list[dict[str, object]] = []
        self.star_transactions: list[StarsTransaction] = []
        self.star_calls: list[tuple[int, int]] = []

    async def create_invoice_link(
        self,
        *,
        title: str,
        description: str,
        payload: str,
        stars: int,
    ) -> str:
        if self.error is not None:
            raise self.error
        self.calls.append(
            {
                "title": title,
                "description": description,
                "payload": payload,
                "stars": stars,
            }
        )
        return "https://t.me/invoice/1"

    async def get_star_transactions(
        self, offset: int = 0, limit: int = 100
    ) -> list[StarsTransaction]:
        if self.error is not None:
            raise self.error
        self.star_calls.append((offset, limit))
        return self.star_transactions[offset : offset + limit]


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.commits = 0
        self.rollbacks = 0

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        self.rollbacks += 1


def _build_service(
    payments: FakePaymentRepository,
    users: FakeUserRepository,
    wallets: FakeWalletRepository,
    provider: FakeProvider,
    uow: FakeUnitOfWork,
    *,
    stars_per_credit: Decimal | int = 1,
    min_credits: int = 1,
    max_credits: int = 10_000,
) -> PaymentService:
    return PaymentService(
        cast(PaymentRepositoryInterface, payments),
        cast(UserRepositoryInterface, users),
        cast(WalletRepositoryInterface, wallets),
        cast(PaymentProviderInterface, provider),
        cast(UnitOfWorkInterface, uow),
        stars_per_credit=stars_per_credit,
        min_credits=min_credits,
        max_credits=max_credits,
    )


def _service(
    *,
    user: User | None = None,
    stars_per_credit: Decimal | int = 1,
) -> tuple[
    PaymentService,
    FakePaymentRepository,
    FakeUserRepository,
    FakeWalletRepository,
    FakeProvider,
    FakeUnitOfWork,
]:
    user = user or User(id=uuid7(), first_name="Alice", telegram_id=7777)
    payments = FakePaymentRepository()
    users = FakeUserRepository([user])
    wallets = FakeWalletRepository()
    wallets.wallets[user.id] = Wallet(id=uuid7(), user_id=user.id, balance=0)
    provider = FakeProvider()
    uow = FakeUnitOfWork()
    service = _build_service(
        payments,
        users,
        wallets,
        provider,
        uow,
        stars_per_credit=stars_per_credit,
    )
    return service, payments, users, wallets, provider, uow


def test_payment_service_constructor_and_helpers() -> None:
    payments = FakePaymentRepository()
    user_repository = FakeUserRepository([])
    wallets = FakeWalletRepository()
    provider = FakeProvider()
    uow = FakeUnitOfWork()

    with pytest.raises(ValueError, match="Invalid Stars pricing or credit limits"):
        _build_service(
            payments,
            user_repository,
            wallets,
            provider,
            uow,
            stars_per_credit=0,
        )
    with pytest.raises(ValueError, match="Invalid Stars pricing or credit limits"):
        _build_service(
            payments,
            user_repository,
            wallets,
            provider,
            uow,
            min_credits=0,
        )
    with pytest.raises(ValueError, match="Invalid Stars pricing or credit limits"):
        _build_service(
            payments,
            user_repository,
            wallets,
            provider,
            uow,
            min_credits=10,
            max_credits=5,
        )

    defaults = PaymentService(
        cast(PaymentRepositoryInterface, payments),
        cast(UserRepositoryInterface, user_repository),
        cast(WalletRepositoryInterface, wallets),
        cast(PaymentProviderInterface, provider),
        cast(UnitOfWorkInterface, uow),
    )
    assert defaults.min_credits == 1
    assert defaults.max_credits == 10_000
    assert defaults.stars_for(1) == 1

    equal_bounds = _build_service(
        payments,
        user_repository,
        wallets,
        provider,
        uow,
        min_credits=10,
        max_credits=10,
    )
    assert equal_bounds.min_credits == 10
    assert equal_bounds.max_credits == 10

    service, *_ = _service(stars_per_credit=Decimal("1.5"))
    assert service.min_credits == 1
    assert service.max_credits == 10_000
    assert service.stars_for(1) == 2
    assert service.stars_for(3) == 5
    payment_id = uuid7()
    payload = StarsPaymentPayload(payment_id).encode()
    assert payload == f'{{"payment_id":"{payment_id}"}}'
    parsed = StarsPaymentPayload.parse(payload)
    assert parsed is not None
    assert parsed.payment_id == payment_id
    assert StarsPaymentPayload.parse("not-json") is None
    assert StarsPaymentPayload.parse('{"other": 1}') is None
    assert StarsPaymentPayload.parse('{"payment_id": "bad"}') is None


async def test_create_invoice_branches() -> None:
    user = User(id=uuid7(), first_name="Alice", telegram_id=7777)
    service, payments, _, _, provider, uow = _service(user=user)

    with pytest.raises(ValidationError):
        await service.create_stars_invoice(user, 0, title="Credits", description="desc")
    with pytest.raises(ValidationError):
        await service.create_stars_invoice(
            user, 10001, title="Credits", description="desc"
        )

    existing = Payment(
        id=uuid7(),
        user_id=user.id,
        credits=10,
        stars_amount=10,
        payload="existing",
    )
    await payments.create(existing)
    with pytest.raises(PendingInvoiceExistsError):
        await service.create_stars_invoice(
            user, 10, title="Credits", description="desc"
        )

    payments.payments.clear()
    provider.error = RuntimeError("provider down")
    with pytest.raises(PaymentProviderError, match="Failed to create"):
        await service.create_stars_invoice(
            user, 10, title="Credits", description="desc"
        )
    assert uow.commits == 2
    assert [payment.status for payment in payments.payments.values()] == [
        PaymentStatus.FAILED
    ]
    payments.payments.clear()

    provider.error = None
    payments.create_error = ConflictError("duplicate payment")
    with pytest.raises(ConflictError, match="duplicate payment"):
        await service.create_stars_invoice(
            user, 10, title="Credits", description="desc"
        )
    assert uow.rollbacks == 1
    payments.create_error = None
    payments.payments.clear()

    for credits in (1, 10_000):
        boundary_service, boundary_payments, _, _, boundary_provider, boundary_uow = (
            _service(user=user)
        )
        invoice = await boundary_service.create_stars_invoice(
            user, credits, title="Credits", description="desc"
        )
        assert invoice.credits == credits
        assert invoice.stars == credits
        assert (
            boundary_payments.payments[invoice.payment_id].status
            is PaymentStatus.PENDING
        )
        assert boundary_uow.commits == 2
        assert boundary_provider.calls == [
            {
                "title": "Credits",
                "description": "desc",
                "payload": StarsPaymentPayload(invoice.payment_id).encode(),
                "stars": credits,
            }
        ]

    commits_before = uow.commits
    invoice = await service.create_stars_invoice(
        user, 10, title="Credits", description="desc"
    )
    assert invoice.stars == 10
    assert invoice.credits == 10
    assert invoice.invoice_link == "https://t.me/invoice/1"
    assert len(provider.calls) == 1
    assert provider.calls[0]["title"] == "Credits"
    assert provider.calls[0]["description"] == "desc"
    assert (
        provider.calls[0]["payload"] == StarsPaymentPayload(invoice.payment_id).encode()
    )
    assert provider.calls[0]["stars"] == 10
    payment = payments.payments[invoice.payment_id]
    assert payment.payment_link == "https://t.me/invoice/1"
    assert payment.status is PaymentStatus.PENDING
    assert uow.commits == commits_before + 2


async def test_validate_pre_checkout_all_branches() -> None:
    user = User(id=uuid7(), first_name="Alice", telegram_id=7777)
    service, payments, users, _, provider, _ = _service(user=user)
    invoice = await service.create_stars_invoice(
        user, 10, title="Credits", description="desc"
    )
    payment = payments.payments[invoice.payment_id]
    payload = payment.payload

    assert (
        await service.validate_pre_checkout(payload, 10, "USD")
        == "Unsupported currency"
    )
    assert await service.validate_pre_checkout("bad", 10, "XTR") == "Unknown invoice"
    assert (
        await service.validate_pre_checkout(
            StarsPaymentPayload(uuid7()).encode(), 10, "XTR"
        )
        == "Unknown invoice"
    )

    users.users.clear()
    assert (
        await service.validate_pre_checkout(payload, 10, "XTR")
        == "This account cannot make purchases"
    )
    users.users[user.id] = user
    user.is_blocked = True
    assert (
        await service.validate_pre_checkout(payload, 10, "XTR")
        == "This account cannot make purchases"
    )
    user.is_blocked = False

    assert (
        await service.validate_pre_checkout(payload, 10, "XTR", payer_telegram_id=9999)
        == "This invoice belongs to another account"
    )
    assert (
        await service.validate_pre_checkout(
            payload,
            10,
            "XTR",
            payer_telegram_id=7777,
            telegram_bot_id=9999,
        )
        == "This invoice belongs to another bot"
    )
    assert (
        await service.validate_pre_checkout(payload, 9, "XTR", payer_telegram_id=7777)
        == "Invoice amount mismatch"
    )
    assert (
        await service.validate_pre_checkout(
            payload,
            10,
            "XTR",
            payer_telegram_id=7777,
            telegram_bot_id=provider.bot_id,
        )
        is None
    )

    payment.payer_telegram_id = None
    assert (
        await service.validate_pre_checkout(
            payload, 10, "XTR", payer_telegram_id=9999, telegram_bot_id=provider.bot_id
        )
        == "This invoice belongs to another account"
    )
    assert (
        await service.validate_pre_checkout(
            payload, 10, "XTR", payer_telegram_id=7777, telegram_bot_id=provider.bot_id
        )
        is None
    )

    payment.status = PaymentStatus.CANCELLED
    assert (
        await service.validate_pre_checkout(payload, 10, "XTR", payer_telegram_id=7777)
        == "This invoice is no longer payable"
    )


async def test_handle_successful_payment_branches() -> None:
    user = User(id=uuid7(), first_name="Alice", telegram_id=7777)
    service, payments, users, wallets, provider, uow = _service(user=user)
    invoice = await service.create_stars_invoice(
        user, 10, title="Credits", description="desc"
    )
    payment = payments.payments[invoice.payment_id]
    base = StarsPaymentResult(
        payload=payment.payload,
        telegram_payment_charge_id="charge-1",
        total_amount=10,
        currency="XTR",
        payer_telegram_id=7777,
        telegram_bot_id=provider.bot_id,
    )

    assert (
        await service.handle_successful_payment(
            StarsPaymentResult(
                payload=base.payload,
                telegram_payment_charge_id="charge-bad-currency",
                total_amount=10,
                currency="USD",
            )
        )
        is None
    )
    assert (
        await service.handle_successful_payment(
            StarsPaymentResult(
                payload="not-json",
                telegram_payment_charge_id="charge-bad-payload",
                total_amount=10,
                currency="XTR",
            )
        )
        is None
    )
    assert (
        await service.handle_successful_payment(
            StarsPaymentResult(
                payload=StarsPaymentPayload(uuid7()).encode(),
                telegram_payment_charge_id="charge-missing-payment",
                total_amount=10,
                currency="XTR",
            )
        )
        is None
    )
    assert (
        await service.handle_successful_payment(
            StarsPaymentResult(
                payload=payment.payload,
                telegram_payment_charge_id="",
                total_amount=10,
                currency="XTR",
            )
        )
        is None
    )
    assert (
        await service.handle_successful_payment(
            StarsPaymentResult(
                payload=payment.payload,
                telegram_payment_charge_id="charge-1",
                total_amount=9,
                currency="XTR",
                payer_telegram_id=7777,
            )
        )
        is None
    )
    assert (
        await service.handle_successful_payment(
            StarsPaymentResult(
                payload=payment.payload,
                telegram_payment_charge_id="charge-1",
                total_amount=10,
                currency="XTR",
                payer_telegram_id=9999,
            )
        )
        is None
    )
    assert (
        await service.handle_successful_payment(
            StarsPaymentResult(
                payload=payment.payload,
                telegram_payment_charge_id="charge-1",
                total_amount=10,
                currency="XTR",
                payer_telegram_id=7777,
                telegram_bot_id=9999,
            )
        )
        is None
    )

    users.users.clear()
    assert await service.handle_successful_payment(base) is None
    assert uow.rollbacks >= 1

    users.users[user.id] = user
    wallets.wallets.clear()
    payment.status = PaymentStatus.PENDING
    payment.telegram_payment_charge_id = None
    success = StarsPaymentResult(
        payload=payment.payload,
        telegram_payment_charge_id="charge-success",
        provider_payment_charge_id="provider-charge-success",
        total_amount=10,
        currency="XTR",
        payer_telegram_id=None,
        telegram_bot_id=provider.bot_id,
    )
    completed = await service.handle_successful_payment(success)
    assert completed is not None
    assert completed.payment_id == payment.id
    assert completed.credits == 10
    assert completed.balance == 10
    assert completed.telegram_id == 7777
    assert user.id in wallets.wallets
    assert isinstance(wallets.wallets[user.id].id, UUID)
    assert payment.status is PaymentStatus.COMPLETED
    assert payment.completed_at is not None
    assert payment.telegram_payment_charge_id == "charge-success"
    assert payment.provider_payment_charge_id == "provider-charge-success"
    assert payment.payer_telegram_id == 7777
    assert payment.telegram_bot_id == provider.bot_id
    assert len(wallets.transactions) == 1
    transaction = wallets.transactions[0]
    assert transaction.type is TransactionType.TOP_UP
    assert transaction.description == f"Telegram Stars payment {payment.id}"
    assert transaction.payment_id == payment.id
    assert uow.commits >= 1
    rollbacks_before_replay = uow.rollbacks
    assert await service.handle_successful_payment(success) is None
    assert uow.rollbacks == rollbacks_before_replay


async def test_cancel_and_lookup_payment_branches() -> None:
    user = User(id=uuid7(), first_name="Alice", telegram_id=7777)
    service, payments, _, _, _, uow = _service(user=user)
    invoice = await service.create_stars_invoice(
        user, 10, title="Credits", description="desc"
    )
    payment = payments.payments[invoice.payment_id]

    assert await service.get_pending_invoice(user.id) == payment
    assert await service.get_user_payment(user.id, payment.id) == payment
    assert await service.get_user_payment(uuid7(), payment.id) is None
    assert len(await service.list_user_payments(user.id)) == 1
    assert (
        await service.list_user_payments(user.id, status=PaymentStatus.COMPLETED) == []
    )
    second_pending = Payment(
        id=uuid7(),
        user_id=user.id,
        credits=20,
        stars_amount=20,
        payload="payload-2",
    )
    third_pending = Payment(
        id=uuid7(),
        user_id=user.id,
        credits=30,
        stars_amount=30,
        payload="payload-3",
    )
    await payments.create(second_pending)
    await payments.create(third_pending)
    page = await service.list_user_payments(user.id, skip=1, limit=1)
    assert page == [second_pending]
    payments.payments.pop(second_pending.id)
    payments.payments.pop(third_pending.id)

    with pytest.raises(PaymentNotFoundError):
        await service.cancel_pending(uuid7(), payment.id)
    with pytest.raises(PaymentNotFoundError):
        await service.cancel_pending(user.id, uuid7())
    await service.cancel_pending(user.id, payment.id)
    assert payment.status is PaymentStatus.CANCELLED
    assert uow.commits >= 1
    with pytest.raises(PaymentNotPendingError):
        await service.cancel_pending(user.id, payment.id)

    second_invoice = await service.create_stars_invoice(
        user, 10, title="Credits", description="desc"
    )
    original = payments.cancel_pending

    async def cancel_false(_payment_id: UUID) -> bool:
        return False

    payments.cancel_pending = cancel_false  # type: ignore[method-assign]
    with pytest.raises(PaymentNotPendingError):
        await service.cancel_pending(user.id, second_invoice.payment_id)
    payments.cancel_pending = original  # type: ignore[method-assign]


async def test_handle_successful_payment_rolls_back_on_wallet_error() -> None:
    user = User(id=uuid7(), first_name="Alice", telegram_id=7777)
    service, payments, _, wallets, provider, uow = _service(user=user)
    invoice = await service.create_stars_invoice(
        user, 10, title="Credits", description="desc"
    )
    payment = payments.payments[invoice.payment_id]
    result = StarsPaymentResult(
        payload=payment.payload,
        telegram_payment_charge_id="charge-wallet-fail",
        total_amount=10,
        currency="XTR",
        payer_telegram_id=7777,
        telegram_bot_id=provider.bot_id,
    )
    wallets.credit_error = RuntimeError("credit failed")
    with pytest.raises(RuntimeError, match="credit failed"):
        await service.handle_successful_payment(result)
    assert uow.rollbacks >= 1


async def test_handle_successful_payment_credits_existing_wallet() -> None:
    user = User(id=uuid7(), first_name="Alice", telegram_id=7777)
    service, payments, _, wallets, provider, uow = _service(user=user)
    invoice = await service.create_stars_invoice(
        user, 10, title="Credits", description="desc"
    )
    payment = payments.payments[invoice.payment_id]
    wallet = wallets.wallets[user.id]
    wallet.balance = 5
    result = StarsPaymentResult(
        payload=payment.payload,
        telegram_payment_charge_id="charge-existing-wallet",
        total_amount=10,
        currency="XTR",
        payer_telegram_id=7777,
        telegram_bot_id=provider.bot_id,
    )
    completed = await service.handle_successful_payment(result)
    assert completed is not None
    assert completed.balance == 15
    assert wallets.wallets[user.id] is wallet
    assert wallet.balance == 15
    assert uow.commits >= 1


async def test_create_invoice_maps_pending_unique_conflict() -> None:
    user = User(id=uuid7(), first_name="Alice", telegram_id=7777)
    service, payments, _, _, provider, uow = _service(user=user)
    payments.create_error = PendingInvoiceExistsError()
    with pytest.raises(PendingInvoiceExistsError):
        await service.create_stars_invoice(
            user, 10, title="Credits", description="desc"
        )
    assert provider.calls == []
    assert uow.rollbacks == 1


async def test_reconcile_stars_payments_credits_missed_payment() -> None:
    user = User(id=uuid7(), first_name="Alice", telegram_id=7777)
    service, payments, _, wallets, provider, _ = _service(user=user)
    invoice = await service.create_stars_invoice(
        user, 10, title="Credits", description="desc"
    )
    payment = payments.payments[invoice.payment_id]
    provider.star_transactions = [
        StarsTransaction(id="", amount=10, invoice_payload=payment.payload),
        StarsTransaction(id="negative", amount=-10, invoice_payload=payment.payload),
        StarsTransaction(id="bad-payload", amount=10, invoice_payload="not-json"),
        StarsTransaction(
            id="missing-payment",
            amount=10,
            invoice_payload=StarsPaymentPayload(uuid7()).encode(),
        ),
        StarsTransaction(
            id="charge-reconcile",
            amount=10,
            invoice_payload=payment.payload,
            payer_telegram_id=7777,
        ),
        StarsTransaction(
            id="charge-reconcile",
            amount=10,
            invoice_payload=payment.payload,
            payer_telegram_id=7777,
        ),
    ]
    assert await service.reconcile_stars_payments(limit=10) == 1
    assert provider.star_calls == [(0, 10)]
    assert payment.status is PaymentStatus.COMPLETED
    assert payment.telegram_payment_charge_id == "charge-reconcile"
    assert wallets.wallets[user.id].balance == 10
    assert len(wallets.transactions) == 1

    assert await service.reconcile_stars_payments(limit=10) == 0
    assert wallets.wallets[user.id].balance == 10


async def test_reconcile_stars_payments_pagination_and_limits() -> None:
    service, payments, _, _, provider, _ = _service()
    provider.star_transactions = [
        StarsTransaction(id="tx-1", amount=1),
        StarsTransaction(id="tx-2", amount=1),
    ]
    assert await service.reconcile_stars_payments(limit=0, max_pages=2) == 0
    assert provider.star_calls == []
    assert await service.reconcile_stars_payments(limit=1, max_pages=0) == 0
    assert provider.star_calls == []

    assert await service.reconcile_stars_payments(limit=2, max_pages=3) == 0
    assert provider.star_calls == [(0, 2), (2, 2)]
    assert payments.reconcile_offset == 2

    # New transactions appended after the saved cursor are picked up next run.
    provider.star_calls.clear()
    provider.star_transactions.append(StarsTransaction(id="tx-3", amount=1))
    assert await service.reconcile_stars_payments(limit=2, max_pages=3) == 0
    assert provider.star_calls == [(2, 2)]
    assert payments.reconcile_offset == 3

    # Max pages limits work per run and the cursor continues on the next call.
    service, payments, _, _, provider, _ = _service()
    provider.star_transactions = [
        StarsTransaction(id=f"tx-{i}", amount=1) for i in range(5)
    ]
    assert await service.reconcile_stars_payments(limit=2, max_pages=2) == 0
    assert provider.star_calls == [(0, 2), (2, 2)]
    assert payments.reconcile_offset == 4
    provider.star_calls.clear()
    assert await service.reconcile_stars_payments(limit=2, max_pages=2) == 0
    assert provider.star_calls == [(4, 2)]
    assert payments.reconcile_offset == 5

    service, payments, _, _, provider, _ = _service()
    provider.star_transactions = [
        StarsTransaction(id="same", amount=1) for _ in range(4)
    ]
    assert await service.reconcile_stars_payments(limit=2, max_pages=3) == 0
    assert provider.star_calls == [(0, 2), (2, 2)]
    assert payments.reconcile_offset == 4

    service, payments, _, _, provider, _ = _service()
    provider.star_transactions = [
        StarsTransaction(id=f"tx-{i}", amount=1) for i in range(3)
    ]
    payments.reconcile_offset = 1
    assert await service.reconcile_stars_payments(limit=1, max_pages=1) == 0
    assert provider.star_calls == [(1, 1)]
    assert payments.reconcile_offset == 2


async def test_invoice_link_attachment_and_provider_failure_edge_cases() -> None:
    user = User(id=uuid7(), first_name="Alice", telegram_id=7777)
    service, payments, _, _, provider, uow = _service(user=user)

    payments.attach_result = False
    with pytest.raises(PaymentNotPendingError, match="cancelled before"):
        await service.create_stars_invoice(
            user, 10, title="Credits", description="desc"
        )
    assert uow.rollbacks == 1
    payments.attach_result = True
    payments.payments.clear()

    provider.error = RuntimeError("provider down")
    payments.mark_failed_error = RuntimeError("db down")
    with pytest.raises(PaymentProviderError):
        await service.create_stars_invoice(
            user, 10, title="Credits", description="desc"
        )
    assert uow.rollbacks == 2
    payments.mark_failed_error = None


async def test_expire_stale_pending_invoices() -> None:
    from datetime import UTC, datetime, timedelta

    user = User(id=uuid7(), first_name="Alice", telegram_id=7777)
    service, payments, _, _, _, uow = _service(user=user)
    stale = Payment(
        id=uuid7(),
        user_id=user.id,
        credits=10,
        stars_amount=10,
        payload="stale",
        created_at=datetime.now(UTC) - timedelta(hours=1),
    )
    fresh = Payment(
        id=uuid7(),
        user_id=user.id,
        credits=10,
        stars_amount=10,
        payload="fresh",
        created_at=datetime.now(UTC),
    )
    await payments.create(stale)
    await payments.create(fresh)
    cutoff = datetime.now(UTC) - timedelta(minutes=5)
    assert await service.expire_stale_invoices(cutoff) == 1
    assert payments.payments[stale.id].status is PaymentStatus.FAILED
    assert payments.payments[fresh.id].status is PaymentStatus.PENDING
    assert uow.commits == 1

    # No stale invoices -> rollback and zero result.
    assert await service.expire_stale_invoices(cutoff) == 0
    assert uow.rollbacks == 1

    # Repository error is rolled back and re-raised.
    original = payments.list_stale_pending_invoices
    payments.list_stale_pending_invoices = AsyncMock(
        side_effect=RuntimeError("list failed")
    )
    with pytest.raises(RuntimeError, match="list failed"):
        await service.expire_stale_invoices(cutoff)
    payments.list_stale_pending_invoices = original
