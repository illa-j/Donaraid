from decimal import Decimal
from uuid import UUID, uuid7

import pytest

from domain.entities import (
    Payment,
    StarsPaymentResult,
    Transaction,
    User,
    Wallet,
)
from domain.enums import PaymentStatus, TransactionType
from domain.exceptions import (
    PaymentNotFoundError,
    PaymentNotPendingError,
    PaymentProviderError,
    PendingInvoiceExistsError,
    ValidationError,
)
from domain.services.payment import (
    PaymentService,
    payment_id_from_payload,
    payload_for_payment,
)


class FakePaymentRepository:
    def __init__(self) -> None:
        self.payments: dict[UUID, Payment] = {}

    async def create(self, payment: Payment) -> Payment:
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
        wallet = self.wallets[user_id]
        wallet.balance += amount
        self.credit_calls.append((user_id, amount, {"type": type}))
        return Transaction(
            id=uuid7(),
            wallet_id=wallet.id,
            type=type,
            amount=amount,
            balance_after=wallet.balance,
            description=description,
            payment_id=payment_id,
            generation_id=generation_id,
        )


class FakeProvider:
    def __init__(self) -> None:
        self.bot_id = 123456
        self.error: Exception | None = None
        self.calls: list[dict[str, object]] = []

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


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.commits = 0
        self.rollbacks = 0

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        self.rollbacks += 1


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
    service = PaymentService(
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

    with pytest.raises(ValueError):
        PaymentService(
            payments, user_repository, wallets, provider, uow,
            stars_per_credit=0,
        )
    with pytest.raises(ValueError):
        PaymentService(
            payments, user_repository, wallets, provider, uow,
            min_credits=0,
        )
    with pytest.raises(ValueError):
        PaymentService(
            payments, user_repository, wallets, provider, uow,
            min_credits=10, max_credits=5,
        )

    service, *_ = _service(stars_per_credit=Decimal("1.5"))
    assert service.stars_for(1) == 2
    assert service.stars_for(3) == 5
    payment_id = uuid7()
    payload = payload_for_payment(payment_id)
    assert payment_id_from_payload(payload) == payment_id
    assert payment_id_from_payload("not-json") is None
    assert payment_id_from_payload('{"other": 1}') is None
    assert payment_id_from_payload('{"payment_id": "bad"}') is None


async def test_create_invoice_branches() -> None:
    user = User(id=uuid7(), first_name="Alice", telegram_id=7777)
    service, payments, _, _, provider, uow = _service(user=user)

    with pytest.raises(ValidationError):
        await service.create_stars_invoice(
            user, 0, title="Credits", description="desc"
        )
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
    with pytest.raises(PaymentProviderError):
        await service.create_stars_invoice(
            user, 10, title="Credits", description="desc"
        )
    assert uow.rollbacks == 1
    payments.payments.clear()

    provider.error = None
    invoice = await service.create_stars_invoice(
        user, 10, title="Credits", description="desc"
    )
    assert invoice.stars == 10
    assert invoice.credits == 10
    assert len(provider.calls) == 1
    payment = payments.payments[invoice.payment_id]
    assert payment.payment_link == "https://t.me/invoice/1"
    assert uow.commits == 1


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
    assert (
        await service.validate_pre_checkout("bad", 10, "XTR")
        == "Unknown invoice"
    )
    assert (
        await service.validate_pre_checkout(
            payload_for_payment(uuid7()), 10, "XTR"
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
        await service.validate_pre_checkout(
            payload, 10, "XTR", payer_telegram_id=9999
        )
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
        await service.validate_pre_checkout(
            payload, 9, "XTR", payer_telegram_id=7777
        )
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

    payment.status = PaymentStatus.CANCELLED
    assert (
        await service.validate_pre_checkout(
            payload, 10, "XTR", payer_telegram_id=7777
        )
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
                payload=payload_for_payment(uuid7()),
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
        total_amount=10,
        currency="XTR",
        payer_telegram_id=7777,
        telegram_bot_id=provider.bot_id,
    )
    completed = await service.handle_successful_payment(success)
    assert completed is not None
    assert completed.credits == 10
    assert completed.balance == 10
    assert user.id in wallets.wallets
    assert uow.commits >= 1
    assert await service.handle_successful_payment(success) is None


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
        await service.list_user_payments(
            user.id, status=PaymentStatus.COMPLETED
        )
        == []
    )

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
