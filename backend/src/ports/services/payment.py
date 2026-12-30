from abc import abstractmethod
from datetime import datetime
from uuid import UUID

from domain.entities import (
    Payment,
    PaymentCompleted,
    StarsInvoice,
    StarsPaymentResult,
    User,
)
from domain.enums import PaymentStatus
from ports.services import ReadOnlyCrudServiceInterface


class PaymentServiceInterface(ReadOnlyCrudServiceInterface[Payment]):
    @property
    @abstractmethod
    def min_credits(self) -> int: ...

    @property
    @abstractmethod
    def max_credits(self) -> int: ...

    @abstractmethod
    def stars_for(self, credits: int) -> int: ...

    @abstractmethod
    async def create_stars_invoice(
        self,
        user: User,
        credits: int,
        *,
        title: str,
        description: str,
    ) -> StarsInvoice: ...

    @abstractmethod
    async def validate_pre_checkout(
        self,
        payload: str,
        total_amount: int,
        currency: str,
        *,
        payer_telegram_id: int | None = None,
        telegram_bot_id: int | None = None,
    ) -> str | None: ...

    @abstractmethod
    async def handle_successful_payment(
        self, result: StarsPaymentResult
    ) -> PaymentCompleted | None: ...

    @abstractmethod
    async def get_pending_invoice(self, user_id: UUID) -> Payment | None: ...

    @abstractmethod
    async def cancel_pending(self, user_id: UUID, payment_id: UUID) -> None: ...

    @abstractmethod
    async def list_user_payments(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        status: PaymentStatus | None = None,
    ) -> list[Payment]: ...

    @abstractmethod
    async def get_user_payment(
        self, user_id: UUID, payment_id: UUID
    ) -> Payment | None: ...

    @abstractmethod
    async def reconcile_stars_payments(
        self, *, limit: int = 100, max_pages: int = 10
    ) -> int: ...

    @abstractmethod
    async def expire_stale_invoices(
        self, created_before: datetime, *, limit: int = 100
    ) -> int: ...
