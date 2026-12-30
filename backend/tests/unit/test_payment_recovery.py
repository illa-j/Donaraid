import asyncio
import json
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid7

import pytest

from adapters.bot.runtime import PaymentRecoveryWorker
from adapters.payments import PAYMENT_RETRY_QUEUE_KEY, RedisPaymentRetryQueue
from domain.entities import PaymentCompleted, StarsPaymentResult
from domain.exceptions import DatabaseError
from tests.support import FakePaymentRetryQueue


class FakeRedis:
    def __init__(self) -> None:
        self.hashes: dict[str, dict[str, str | bytes]] = {}

    async def hset(self, name: str, key: str, value: str) -> int:
        self.hashes.setdefault(name, {})[key] = value
        return 1

    async def hgetall(self, name: str) -> dict[str, str | bytes]:
        return dict(self.hashes.get(name, {}))

    async def hdel(self, name: str, *keys: str) -> int:
        bucket = self.hashes.get(name, {})
        removed = 0
        for key in keys:
            if key in bucket:
                del bucket[key]
                removed += 1
        return removed


def _result(charge_id: str = "charge-1") -> StarsPaymentResult:
    return StarsPaymentResult(
        payload='{"payment_id":"p1"}',
        telegram_payment_charge_id=charge_id,
        provider_payment_charge_id="provider-1",
        total_amount=100,
        currency="XTR",
        payer_telegram_id=7777,
        telegram_bot_id=123456,
        refunded=False,
    )


async def test_redis_payment_retry_queue_roundtrip_and_validation() -> None:
    redis = FakeRedis()
    queue = RedisPaymentRetryQueue(redis)  # type: ignore[arg-type]
    first = _result("charge-1")
    second = _result("charge-2")
    await queue.enqueue(first)
    await queue.enqueue(second)
    assert PAYMENT_RETRY_QUEUE_KEY in redis.hashes

    pending = await queue.list_pending()
    assert pending == [first, second]
    assert await queue.list_pending(limit=1) == [first]
    assert await queue.list_pending(limit=0) == []

    await queue.acknowledge("charge-1")
    assert await queue.list_pending() == [second]
    await queue.acknowledge("")
    assert await queue.list_pending() == [second]

    with pytest.raises(ValueError, match="charge id is required"):
        await queue.enqueue(_result(""))


async def test_redis_payment_retry_queue_discards_malformed_entries() -> None:
    redis = FakeRedis()
    queue = RedisPaymentRetryQueue(redis, key="custom:payments")  # type: ignore[arg-type]
    valid = _result("charge-valid")
    redis.hashes["custom:payments"] = {
        "broken-json": "{not-json",
        "wrong-shape": json.dumps({"payload": "p"}),
        "list": "[]",
        "bytes": json.dumps(
            {
                "payload": valid.payload,
                "telegram_payment_charge_id": valid.telegram_payment_charge_id,
                "provider_payment_charge_id": None,
                "total_amount": valid.total_amount,
                "currency": valid.currency,
                "payer_telegram_id": valid.payer_telegram_id,
                "telegram_bot_id": None,
                "refunded": False,
            }
        ).encode(),
    }
    pending = await queue.list_pending()
    assert len(pending) == 1
    assert pending[0].telegram_payment_charge_id == valid.telegram_payment_charge_id
    assert set(redis.hashes["custom:payments"]) == {"bytes"}


def _scope(services: SimpleNamespace):
    @asynccontextmanager
    async def services_scope():
        yield services

    return services_scope


async def test_recovery_worker_processes_queue_and_skips_failures() -> None:
    payment_service = AsyncMock()
    completed = PaymentCompleted(
        payment_id=uuid7(),
        user_id=uuid7(),
        credits=100,
        balance=100,
        telegram_id=7777,
    )
    payment_service.handle_successful_payment.side_effect = [
        DatabaseError("temporary"),
        completed,
        None,
    ]
    services = SimpleNamespace(payment_service=payment_service)
    queue = FakePaymentRetryQueue()
    for charge_id in ("charge-fail", "charge-ok", "charge-replay"):
        await queue.enqueue(_result(charge_id))
    worker = PaymentRecoveryWorker(
        _scope(services),  # type: ignore[arg-type]
        queue,
        retry_interval_seconds=1,
        reconcile_interval_seconds=60,
    )

    assert await worker.process_retry_queue() == 1
    assert payment_service.handle_successful_payment.await_count == 3
    assert list(queue.pending) == ["charge-fail"]
    assert queue.acknowledged == ["charge-ok", "charge-replay"]


async def test_recovery_worker_reconcile_and_validation() -> None:
    payment_service = AsyncMock()
    payment_service.reconcile_stars_payments.return_value = 2
    services = SimpleNamespace(payment_service=payment_service)
    queue = FakePaymentRetryQueue()
    with pytest.raises(ValueError, match="intervals must be positive"):
        PaymentRecoveryWorker(
            _scope(services),  # type: ignore[arg-type]
            queue,
            retry_interval_seconds=0,
            reconcile_interval_seconds=60,
        )
    with pytest.raises(ValueError, match="limits must be positive"):
        PaymentRecoveryWorker(
            _scope(services),  # type: ignore[arg-type]
            queue,
            retry_interval_seconds=1,
            reconcile_interval_seconds=60,
            reconcile_limit=0,
        )

    worker = PaymentRecoveryWorker(
        _scope(services),  # type: ignore[arg-type]
        queue,
        retry_interval_seconds=1,
        reconcile_interval_seconds=60,
        reconcile_limit=25,
    )
    assert await worker.reconcile_payments() == 2
    payment_service.reconcile_stars_payments.assert_awaited_once_with(limit=25)


async def test_recovery_worker_run_survives_errors_and_cancels() -> None:
    payment_service = AsyncMock()
    reached_reconcile = asyncio.Event()

    async def reconcile(**_kwargs):
        reached_reconcile.set()
        return 0

    payment_service.reconcile_stars_payments.side_effect = reconcile
    services = SimpleNamespace(payment_service=payment_service)
    queue = FakePaymentRetryQueue()
    queue.pending_error = RuntimeError("redis down")
    worker = PaymentRecoveryWorker(
        _scope(services),  # type: ignore[arg-type]
        queue,
        retry_interval_seconds=3600,
        reconcile_interval_seconds=3600,
    )
    task = asyncio.create_task(worker.run())
    try:
        await asyncio.wait_for(reached_reconcile.wait(), timeout=1)
        await asyncio.sleep(0)
    finally:
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
