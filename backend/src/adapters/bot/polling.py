import asyncio
import logging
import os
import socket
from contextlib import suppress
from uuid import uuid4

from aiogram.fsm.storage.redis import RedisStorage
from redis.asyncio import Redis

from adapters.bot.container import BotContainer
from adapters.bot.runtime import (
    ALLOWED_UPDATES,
    BOT_COMMANDS,
    PaymentRecoveryWorker,
    PollingLeaderLock,
    PollingLeaderLostError,
    build_bot,
    build_dispatcher,
)
from adapters.payments import RedisPaymentRetryQueue
from adapters.settings import settings

logger = logging.getLogger(__name__)

POLLING_LEADER_LOCK_KEY = "donaraid:bot:polling:leader"


def _lock_owner() -> str:
    return f"{socket.gethostname()}:{os.getpid()}:{uuid4().hex}"


async def _renew_lock(lock: PollingLeaderLock, ttl_seconds: int) -> None:
    interval = max(ttl_seconds / 3, 1.0)
    while True:
        await asyncio.sleep(interval)
        if not await lock.renew():
            raise PollingLeaderLostError("Bot polling leader lock was lost")


async def run_polling() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    container = BotContainer()
    redis_client = Redis.from_url(
        settings.REDIS_SETTINGS.REDIS_URL,
        decode_responses=True,
    )
    ttl_seconds = settings.TELEGRAM_BOT_SETTINGS.TELEGRAM_BOT_POLLING_LOCK_TTL_SECONDS
    lock = PollingLeaderLock(
        redis_client,
        key=POLLING_LEADER_LOCK_KEY,
        owner=_lock_owner(),
        ttl_seconds=ttl_seconds,
    )
    try:
        while not await lock.acquire():
            logger.info("Another bot instance is polling; standing by for leader lock")
            await asyncio.sleep(
                settings.TELEGRAM_BOT_SETTINGS.TELEGRAM_BOT_POLLING_LOCK_RETRY_SECONDS
            )
        bot = build_bot()
        storage = RedisStorage.from_url(settings.REDIS_SETTINGS.REDIS_URL)
        retry_queue = RedisPaymentRetryQueue(redis_client)
        dispatcher = build_dispatcher(
            container.services_scope,
            storage=storage,
            redis_client=redis_client,
            payment_retry_queue=retry_queue,
        )
        bot_settings = settings.TELEGRAM_BOT_SETTINGS
        recovery_worker = PaymentRecoveryWorker(
            container.services_scope,
            retry_queue,
            retry_interval_seconds=bot_settings.TELEGRAM_BOT_PAYMENT_RETRY_INTERVAL_SECONDS,
            reconcile_interval_seconds=(
                bot_settings.TELEGRAM_BOT_PAYMENT_RECONCILE_INTERVAL_SECONDS
            ),
            retry_batch_size=bot_settings.TELEGRAM_BOT_PAYMENT_RETRY_BATCH_SIZE,
            reconcile_limit=bot_settings.TELEGRAM_BOT_PAYMENT_RECONCILE_LIMIT,
        )
        try:
            await bot.delete_webhook(drop_pending_updates=False)
            await bot.set_my_commands(BOT_COMMANDS)
            logger.info("Starting Donaraid bot polling as leader")
            polling_task = asyncio.create_task(
                dispatcher.start_polling(
                    bot,
                    allowed_updates=ALLOWED_UPDATES,
                )
            )
            keepalive_task = asyncio.create_task(_renew_lock(lock, ttl_seconds))
            worker_task = asyncio.create_task(recovery_worker.run())
            try:
                done, _ = await asyncio.wait(
                    {polling_task, keepalive_task, worker_task},
                    return_when=asyncio.FIRST_COMPLETED,
                )
                for task in (keepalive_task, polling_task, worker_task):
                    if task in done:
                        task.result()
            finally:
                for task in (keepalive_task, polling_task, worker_task):
                    if not task.done():
                        task.cancel()
                with suppress(asyncio.CancelledError):
                    await asyncio.gather(
                        keepalive_task,
                        polling_task,
                        worker_task,
                        return_exceptions=True,
                    )
        finally:
            with suppress(Exception):
                await bot.session.close()
    finally:
        with suppress(Exception):
            await lock.release()
        await redis_client.aclose()
        await container.close()
