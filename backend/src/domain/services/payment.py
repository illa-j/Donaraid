import json
import logging
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID, uuid7

from domain.entities import (
    Payment,
    PaymentCompleted,
    StarsInvoice,
    StarsPaymentResult,
    StarsTransaction,
    User,
    Wallet,
)
from domain.enums import PaymentStatus, TransactionType
from domain.exceptions import (
    DomainError,
    PaymentNotFoundError,
    PaymentNotPendingError,
    PaymentProviderError,
    PendingInvoiceExistsError,
    ValidationError,
)
from domain.services import ReadOnlyCrudService
from ports.repositories import (
    PaymentRepositoryInterface,
    UnitOfWorkInterface,
    UserRepositoryInterface,
    WalletRepositoryInterface,
)
from ports.services import (
    PaymentProviderInterface,
    PaymentServiceInterface,
)

logger = logging.getLogger(__name__)

STARS_CURRENCY = "XTR"


def payload_for_payment(payment_id: UUID) -> str:
    return json.dumps({"payment_id": str(payment_id)}, separators=(",", ":"))


def payment_id_from_payload(payload: str) -> UUID | None:
    try:
        raw = json.loads(payload)["payment_id"]
        return UUID(str(raw))
    except json.JSONDecodeError, KeyError, TypeError, ValueError:
        return None


class PaymentService(ReadOnlyCrudService[Payment], PaymentServiceInterface):
    repository: PaymentRepositoryInterface

    def __init__(
        self,
        repository: PaymentRepositoryInterface,
        user_repository: UserRepositoryInterface,
        wallet_repository: WalletRepositoryInterface,
        provider: PaymentProviderInterface,
        uow: UnitOfWorkInterface,
        stars_per_credit: Decimal | int = 1,
        min_credits: int = 1,
        max_credits: int = 10_000,
    ) -> None:
        super().__init__(repository, uow)
        self.user_repository = user_repository
        self.wallet_repository = wallet_repository
        self.provider = provider
        self.stars_per_credit = Decimal(str(stars_per_credit))
        self._min_credits = min_credits
        self._max_credits = max_credits
        if self.stars_per_credit <= 0 or min_credits <= 0 or max_credits < min_credits:
            raise ValueError("Invalid Stars pricing or credit limits")

    @property
    def min_credits(self) -> int:
        return self._min_credits

    @property
    def max_credits(self) -> int:
        return self._max_credits

    def stars_for(self, credits: int) -> int:
        return int(
            (self.stars_per_credit * credits).to_integral_value(rounding=ROUND_HALF_UP)
        )

    async def create_stars_invoice(
        self,
        user: User,
        credits: int,
        *,
        title: str,
        description: str,
    ) -> StarsInvoice:
        if credits < self._min_credits or credits > self._max_credits:
            raise ValidationError(
                "credits",
                f"Credits must be between {self._min_credits} and {self._max_credits}",
            )
        if await self.repository.find_pending_by_user(user.id) is not None:
            raise PendingInvoiceExistsError()

        payment_id = uuid7()
        stars = self.stars_for(credits)
        payload = payload_for_payment(payment_id)
        payment = Payment(
            id=payment_id,
            user_id=user.id,
            credits=credits,
            stars_amount=stars,
            payload=payload,
            status=PaymentStatus.PENDING,
            payer_telegram_id=user.telegram_id,
            telegram_bot_id=self.provider.bot_id,
        )
        try:
            await self.repository.create(payment)
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise

        try:
            link = await self.provider.create_invoice_link(
                title=title,
                description=description,
                payload=payload,
                stars=stars,
            )
        except Exception as exc:
            await self._mark_invoice_failed(payment_id)
            if isinstance(exc, DomainError):
                raise
            raise PaymentProviderError(
                "Failed to create Telegram Stars invoice"
            ) from exc

        try:
            attached = await self.repository.attach_invoice_link(payment_id, link)
            if not attached:
                await self.uow.rollback()
                raise PaymentNotPendingError(
                    "The invoice was cancelled before it could be linked"
                )
            await self.uow.commit()
        except PaymentNotPendingError:
            raise
        except Exception:
            await self.uow.rollback()
            raise
        logger.info(
            "Created Stars invoice payment=%s credits=%d stars=%d user=%s",
            payment_id,
            credits,
            stars,
            user.id,
        )
        return StarsInvoice(
            payment_id=payment_id,
            invoice_link=link,
            stars=stars,
            credits=credits,
        )

    async def _mark_invoice_failed(self, payment_id: UUID) -> None:
        try:
            await self.repository.mark_failed(payment_id)
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            logger.exception("Failed to mark payment %s as failed", payment_id)

    async def validate_pre_checkout(
        self,
        payload: str,
        total_amount: int,
        currency: str,
        *,
        payer_telegram_id: int | None = None,
        telegram_bot_id: int | None = None,
    ) -> str | None:
        if currency != STARS_CURRENCY:
            return "Unsupported currency"
        payment_id = payment_id_from_payload(payload)
        if payment_id is None:
            return "Unknown invoice"
        payment = await self.repository.get_by_id(payment_id)
        if payment is None:
            return "Unknown invoice"
        if payment.status is not PaymentStatus.PENDING:
            return "This invoice is no longer payable"
        owner = await self.user_repository.get_by_id(payment.user_id)
        if owner is None or owner.is_blocked:
            return "This account cannot make purchases"
        expected_payer = payment.payer_telegram_id or owner.telegram_id
        if payer_telegram_id is None or (
            expected_payer is not None and payer_telegram_id != expected_payer
        ):
            return "This invoice belongs to another account"
        if (
            payment.telegram_bot_id is not None
            and telegram_bot_id is not None
            and payment.telegram_bot_id != telegram_bot_id
        ):
            return "This invoice belongs to another bot"
        if total_amount != payment.stars_amount:
            logger.error(
                "Payment %s expects %d XTR but checkout asks %d",
                payment.id,
                payment.stars_amount,
                total_amount,
            )
            return "Invoice amount mismatch"
        return None

    async def handle_successful_payment(
        self, result: StarsPaymentResult
    ) -> PaymentCompleted | None:
        if result.currency != STARS_CURRENCY:
            logger.error("Paid update with unexpected currency %s", result.currency)
            return None
        payment_id = payment_id_from_payload(result.payload)
        if payment_id is None:
            logger.error("Paid update with an unreadable payload")
            return None
        payment = await self.repository.get_by_id(payment_id)
        if payment is None:
            logger.error(
                "No payment row for charge %s",
                result.telegram_payment_charge_id,
            )
            return None
        if not result.telegram_payment_charge_id:
            logger.error("Stars charge lacks its charge id")
            return None

        existing = await self.repository.find_by_telegram_charge_id(
            result.telegram_payment_charge_id
        )
        if existing is not None:
            return None
        if result.total_amount != payment.stars_amount:
            logger.error(
                "Payment %s reports %d XTR, row says %d; refusing to credit",
                payment.id,
                result.total_amount,
                payment.stars_amount,
            )
            return None
        payer_telegram_id = result.payer_telegram_id or payment.payer_telegram_id
        if (
            payment.payer_telegram_id is not None
            and result.payer_telegram_id is not None
            and payment.payer_telegram_id != result.payer_telegram_id
        ):
            logger.error("Stars charge came from another payer")
            return None
        if (
            payment.telegram_bot_id is not None
            and result.telegram_bot_id is not None
            and payment.telegram_bot_id != result.telegram_bot_id
        ):
            logger.error("Stars charge came from the wrong bot")
            return None

        try:
            claimed = await self.repository.transition_status(
                payment.id,
                allowed_from=(
                    PaymentStatus.PENDING,
                    PaymentStatus.FAILED,
                    PaymentStatus.CANCELLED,
                ),
                to_status=PaymentStatus.COMPLETED,
                completed_at=datetime.now(UTC),
                telegram_payment_charge_id=result.telegram_payment_charge_id,
                provider_payment_charge_id=result.provider_payment_charge_id,
                payer_telegram_id=payer_telegram_id,
                telegram_bot_id=result.telegram_bot_id or payment.telegram_bot_id,
            )
            if not claimed:
                await self.uow.rollback()
                return None
            user = await self.user_repository.get_by_id(payment.user_id)
            if user is None:
                await self.uow.rollback()
                logger.error(
                    "User %s not found for payment %s",
                    payment.user_id,
                    payment.id,
                )
                return None
            wallet = await self.wallet_repository.get_by_user_id(user.id)
            if wallet is None:
                await self.wallet_repository.create(
                    Wallet(id=uuid7(), user_id=user.id, balance=0)
                )
            transaction = await self.wallet_repository.credit(
                user.id,
                payment.credits,
                type=TransactionType.TOP_UP,
                description=f"Telegram Stars payment {payment.id}",
                payment_id=payment.id,
            )
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise
        logger.info(
            "Payment %s completed: +%d credits to user %s",
            payment.id,
            payment.credits,
            user.id,
        )
        return PaymentCompleted(
            payment_id=payment.id,
            user_id=user.id,
            credits=payment.credits,
            balance=transaction.balance_after,
            telegram_id=user.telegram_id,
        )

    async def get_pending_invoice(self, user_id: UUID) -> Payment | None:
        return await self.repository.find_pending_by_user(user_id)

    async def cancel_pending(self, user_id: UUID, payment_id: UUID) -> None:
        payment = await self.repository.get_by_id(payment_id)
        if payment is None or payment.user_id != user_id:
            raise PaymentNotFoundError()
        if payment.status is not PaymentStatus.PENDING:
            raise PaymentNotPendingError()
        try:
            cancelled = await self.repository.cancel_pending(payment_id)
            if not cancelled:
                raise PaymentNotPendingError("The invoice is no longer pending")
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise

    async def list_user_payments(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        status: PaymentStatus | None = None,
    ) -> list[Payment]:
        return await self.repository.list_by_user(
            user_id, skip=skip, limit=limit, status=status
        )

    async def get_user_payment(self, user_id: UUID, payment_id: UUID) -> Payment | None:
        payment = await self.repository.get_by_id(payment_id)
        if payment is None or payment.user_id != user_id:
            return None
        return payment

    async def expire_stale_invoices(
        self, created_before: datetime, *, limit: int = 100
    ) -> int:
        try:
            stale = await self.repository.list_stale_pending_invoices(
                created_before, limit=limit
            )
            expired = 0
            for payment in stale:
                if await self.repository.mark_failed(payment.id):
                    expired += 1
            if expired:
                await self.uow.commit()
            else:
                await self.uow.rollback()
            return expired
        except Exception:
            await self.uow.rollback()
            raise

    async def reconcile_stars_payments(
        self, *, limit: int = 100, max_pages: int = 10
    ) -> int:
        page_size = min(limit, 100)
        if page_size <= 0 or max_pages <= 0:
            return 0
        offset = await self.repository.get_reconcile_offset()
        saved_offset = offset
        seen: set[str] = set()
        processed = 0
        for _ in range(max_pages):
            transactions = await self.provider.get_star_transactions(
                offset=offset,
                limit=page_size,
            )
            if not transactions:
                break
            new_in_page = 0
            for transaction in transactions:
                if not transaction.id or transaction.id in seen:
                    continue
                seen.add(transaction.id)
                new_in_page += 1
                if await self._reconcile_star_transaction(transaction):
                    processed += 1
            next_offset = offset + len(transactions)
            if next_offset != saved_offset:
                try:
                    await self.repository.set_reconcile_offset(next_offset)
                    await self.uow.commit()
                except Exception:
                    await self.uow.rollback()
                    raise
                saved_offset = next_offset
            offset = next_offset
            if len(transactions) < page_size or new_in_page == 0:
                break
        return processed

    async def _reconcile_star_transaction(self, transaction: StarsTransaction) -> bool:
        if transaction.amount <= 0 or not transaction.invoice_payload:
            return False
        payment_id = payment_id_from_payload(transaction.invoice_payload)
        if payment_id is None:
            return False
        payment = await self.repository.get_by_id(payment_id)
        if payment is None or payment.status is PaymentStatus.COMPLETED:
            return False
        result = StarsPaymentResult(
            payload=transaction.invoice_payload,
            telegram_payment_charge_id=transaction.id,
            total_amount=transaction.amount,
            currency=STARS_CURRENCY,
            payer_telegram_id=transaction.payer_telegram_id,
            telegram_bot_id=self.provider.bot_id,
        )
        return await self.handle_successful_payment(result) is not None
