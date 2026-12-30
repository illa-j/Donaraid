import json
import logging
from collections.abc import Awaitable
from typing import Any, cast

from redis.asyncio import Redis

from domain.entities import StarsPaymentResult
from ports.services import PaymentResultQueueInterface

logger = logging.getLogger(__name__)

PAYMENT_RETRY_QUEUE_KEY = "donaraid:bot:payment_retry"


def _serialize(result: StarsPaymentResult) -> str:
    return json.dumps(
        {
            "payload": result.payload,
            "telegram_payment_charge_id": result.telegram_payment_charge_id,
            "provider_payment_charge_id": result.provider_payment_charge_id,
            "total_amount": result.total_amount,
            "currency": result.currency,
            "payer_telegram_id": result.payer_telegram_id,
            "telegram_bot_id": result.telegram_bot_id,
            "refunded": result.refunded,
        },
        separators=(",", ":"),
    )


def _deserialize(raw: str | bytes) -> StarsPaymentResult:
    text = raw.decode() if isinstance(raw, bytes) else raw
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("Payment retry queue entry is not an object")
    payload = data.get("payload")
    charge_id = data.get("telegram_payment_charge_id")
    total_amount = data.get("total_amount")
    currency = data.get("currency")
    provider_charge_id = data.get("provider_payment_charge_id")
    payer_telegram_id = data.get("payer_telegram_id")
    telegram_bot_id = data.get("telegram_bot_id")
    refunded = data.get("refunded", False)
    if (
        not isinstance(payload, str)
        or not isinstance(charge_id, str)
        or not charge_id
        or not isinstance(total_amount, int)
        or isinstance(total_amount, bool)
        or not isinstance(currency, str)
        or (provider_charge_id is not None and not isinstance(provider_charge_id, str))
        or (
            payer_telegram_id is not None
            and (
                not isinstance(payer_telegram_id, int)
                or isinstance(payer_telegram_id, bool)
            )
        )
        or (
            telegram_bot_id is not None
            and (
                not isinstance(telegram_bot_id, int)
                or isinstance(telegram_bot_id, bool)
            )
        )
        or not isinstance(refunded, bool)
    ):
        raise ValueError("Payment retry queue entry has an invalid shape")
    return StarsPaymentResult(
        payload=payload,
        telegram_payment_charge_id=charge_id,
        provider_payment_charge_id=provider_charge_id,
        total_amount=total_amount,
        currency=currency,
        payer_telegram_id=payer_telegram_id,
        telegram_bot_id=telegram_bot_id,
        refunded=refunded,
    )


class RedisPaymentRetryQueue(PaymentResultQueueInterface):
    def __init__(
        self,
        redis: Redis,
        *,
        key: str = PAYMENT_RETRY_QUEUE_KEY,
    ) -> None:
        self._redis = redis
        self._key = key

    async def enqueue(self, result: StarsPaymentResult) -> None:
        if not result.telegram_payment_charge_id:
            raise ValueError("Telegram payment charge id is required")
        await cast(
            Awaitable[Any],
            self._redis.hset(
                self._key,
                result.telegram_payment_charge_id,
                _serialize(result),
            ),
        )

    async def list_pending(self, limit: int = 100) -> list[StarsPaymentResult]:
        if limit <= 0:
            return []
        entries: dict[Any, Any] = await cast(
            Awaitable[dict[Any, Any]],
            self._redis.hgetall(self._key),
        )
        pending: list[StarsPaymentResult] = []
        for field, raw in entries.items():
            try:
                pending.append(_deserialize(raw))
            except ValueError, TypeError, AttributeError:
                logger.exception(
                    "Discarding malformed Stars payment retry entry field=%s",
                    field,
                )
                await cast(Awaitable[Any], self._redis.hdel(self._key, field))
                continue
            if len(pending) >= limit:
                break
        return pending

    async def acknowledge(self, telegram_payment_charge_id: str) -> None:
        if not telegram_payment_charge_id:
            return
        await cast(
            Awaitable[Any],
            self._redis.hdel(self._key, telegram_payment_charge_id),
        )
