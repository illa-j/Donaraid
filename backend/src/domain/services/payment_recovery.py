import logging
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from datetime import UTC, datetime, timedelta

from ports.services import (
    PaymentResultQueueInterface,
    PaymentServiceInterface,
)

logger = logging.getLogger(__name__)


class PaymentRetryService:
    def __init__(self, queue: PaymentResultQueueInterface) -> None:
        self.queue = queue

    async def process_retry_queue(
        self,
        payment_service_scope: Callable[
            [], AbstractAsyncContextManager[PaymentServiceInterface]
        ],
        *,
        batch_size: int = 100,
    ) -> int:
        pending = await self.queue.list_pending(limit=batch_size)
        processed = 0
        for result in pending:
            try:
                async with payment_service_scope() as payment_service:
                    completed = await payment_service.handle_successful_payment(result)
            except Exception:
                logger.exception(
                    "Failed to replay queued Stars payment charge=%s",
                    result.telegram_payment_charge_id,
                )
                continue
            await self.queue.acknowledge(result.telegram_payment_charge_id)
            if completed is not None:
                processed += 1
                logger.info(
                    "Recovered Stars payment payment=%s user=%s credits=%d",
                    completed.payment_id,
                    completed.user_id,
                    completed.credits,
                )
        return processed


class PaymentReconciliationService:
    async def reconcile_payments(
        self,
        payment_service_scope: Callable[
            [], AbstractAsyncContextManager[PaymentServiceInterface]
        ],
        *,
        limit: int = 100,
        stale_after_seconds: int = 300,
    ) -> int:
        cutoff = datetime.now(UTC) - timedelta(seconds=stale_after_seconds)
        async with payment_service_scope() as payment_service:
            expired = await payment_service.expire_stale_invoices(cutoff, limit=limit)
            if expired:
                logger.info("Expired %d stale invoice(s) without payment link", expired)
            processed = await payment_service.reconcile_stars_payments(limit=limit)
        if processed:
            logger.info("Reconciled %d missed Stars payment(s)", processed)
        return processed
