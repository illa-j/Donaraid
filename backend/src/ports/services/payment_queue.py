from abc import ABC, abstractmethod

from domain.entities import StarsPaymentResult


class PaymentResultQueueInterface(ABC):
    """Durable queue for Stars payment updates that still need processing."""

    @abstractmethod
    async def enqueue(self, result: StarsPaymentResult) -> None: ...

    @abstractmethod
    async def list_pending(self, limit: int = 100) -> list[StarsPaymentResult]: ...

    @abstractmethod
    async def acknowledge(self, telegram_payment_charge_id: str) -> None: ...
