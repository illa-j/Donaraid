from abc import abstractmethod
from datetime import datetime
from uuid import UUID

from domain.entities import Payment
from domain.enums import PaymentStatus
from ports.repositories import CrudRepositoryInterface


class PaymentRepositoryInterface(CrudRepositoryInterface[Payment]):
    @abstractmethod
    async def find_by_payload(self, payload: str) -> Payment | None: ...

    @abstractmethod
    async def find_by_telegram_charge_id(self, charge_id: str) -> Payment | None: ...

    @abstractmethod
    async def find_pending_by_user(self, user_id: UUID) -> Payment | None: ...

    @abstractmethod
    async def list_by_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        status: PaymentStatus | None = None,
    ) -> list[Payment]: ...

    @abstractmethod
    async def transition_status(
        self,
        payment_id: UUID,
        *,
        allowed_from: tuple[PaymentStatus, ...],
        to_status: PaymentStatus,
        **fields: object,
    ) -> bool: ...

    @abstractmethod
    async def mark_completed(
        self,
        payment_id: UUID,
        *,
        telegram_payment_charge_id: str,
        provider_payment_charge_id: str | None = None,
        completed_at: datetime | None = None,
    ) -> bool: ...

    @abstractmethod
    async def cancel_pending(self, payment_id: UUID) -> bool: ...

    @abstractmethod
    async def mark_failed(self, payment_id: UUID) -> bool: ...

    @abstractmethod
    async def attach_invoice_link(
        self, payment_id: UUID, payment_link: str
    ) -> bool: ...

    @abstractmethod
    async def list_stale_pending_invoices(
        self, created_before: datetime, limit: int = 100
    ) -> list[Payment]: ...

    @abstractmethod
    async def get_reconcile_offset(self) -> int: ...

    @abstractmethod
    async def set_reconcile_offset(self, offset: int) -> None: ...
