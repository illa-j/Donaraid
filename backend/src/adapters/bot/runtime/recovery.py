import asyncio
import logging
from collections.abc import Awaitable, Callable

from adapters.bot.middlewares import ServicesScope
from ports.services import PaymentResultQueueInterface

logger = logging.getLogger(__name__)


class PaymentRecoveryWorker:
    """Durably retries queued Stars payments and reconciles with Telegram."""

    def __init__(
        self,
        services_scope: ServicesScope,
        queue: PaymentResultQueueInterface,
        *,
        retry_interval_seconds: float,
        reconcile_interval_seconds: float,
        retry_batch_size: int = 100,
        reconcile_limit: int = 100,
    ) -> None:
        if retry_interval_seconds <= 0 or reconcile_interval_seconds <= 0:
            raise ValueError("Payment recovery intervals must be positive")
        if retry_batch_size <= 0 or reconcile_limit <= 0:
            raise ValueError("Payment recovery limits must be positive")
        self._services_scope = services_scope
        self._queue = queue
        self._retry_interval = retry_interval_seconds
        self._reconcile_interval = reconcile_interval_seconds
        self._retry_batch_size = retry_batch_size
        self._reconcile_limit = reconcile_limit

    async def run(self) -> None:
        loop = asyncio.get_running_loop()
        next_reconcile_at = loop.time()
        while True:
            await self._run_safely(self.process_retry_queue)
            now = loop.time()
            if now >= next_reconcile_at:
                await self._run_safely(self.reconcile_payments)
                next_reconcile_at = loop.time() + self._reconcile_interval
            sleep_for = self._retry_interval
            remaining = next_reconcile_at - loop.time()
            if remaining > 0:
                sleep_for = min(sleep_for, remaining)
            await asyncio.sleep(max(sleep_for, 0))

    async def _run_safely(self, operation: Callable[[], Awaitable[int]]) -> None:
        try:
            await operation()
        except Exception:
            logger.exception("Payment recovery iteration failed")

    async def process_retry_queue(self) -> int:
        pending = await self._queue.list_pending(limit=self._retry_batch_size)
        processed = 0
        for result in pending:
            try:
                async with self._services_scope() as services:
                    completed = (
                        await services.payment_service.handle_successful_payment(result)
                    )
            except Exception:
                logger.exception(
                    "Failed to replay queued Stars payment charge=%s",
                    result.telegram_payment_charge_id,
                )
                continue
            await self._queue.acknowledge(result.telegram_payment_charge_id)
            if completed is not None:
                processed += 1
                logger.info(
                    "Recovered Stars payment payment=%s user=%s credits=%d",
                    completed.payment_id,
                    completed.user_id,
                    completed.credits,
                )
        return processed

    async def reconcile_payments(self) -> int:
        async with self._services_scope() as services:
            processed = await services.payment_service.reconcile_stars_payments(
                limit=self._reconcile_limit
            )
        if processed:
            logger.info("Reconciled %d missed Stars payment(s)", processed)
        return processed
