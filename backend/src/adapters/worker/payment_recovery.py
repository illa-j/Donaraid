import logging
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager

from ports.services import (
    PaymentResultQueueInterface,
    PaymentServiceInterface,
)

logger = logging.getLogger(__name__)

PaymentServiceScope = Callable[[], AbstractAsyncContextManager[PaymentServiceInterface]]


async def process_retry_queue_once(
    queue: PaymentResultQueueInterface,
    payment_service_scope: PaymentServiceScope,
    *,
    batch_size: int = 100,
) -> int:
    pending = await queue.list_pending(limit=batch_size)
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
        await queue.acknowledge(result.telegram_payment_charge_id)
        if completed is not None:
            processed += 1
            logger.info(
                "Recovered Stars payment payment=%s user=%s credits=%d",
                completed.payment_id,
                completed.user_id,
                completed.credits,
            )
    return processed


async def reconcile_payments_once(
    payment_service_scope: PaymentServiceScope,
    *,
    limit: int = 100,
) -> int:
    async with payment_service_scope() as payment_service:
        processed = await payment_service.reconcile_stars_payments(limit=limit)
    if processed:
        logger.info("Reconciled %d missed Stars payment(s)", processed)
    return processed
