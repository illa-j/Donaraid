import asyncio
import logging

from aiogram import Bot
from aiogram.types import Message, PreCheckoutQuery
from sqlalchemy.exc import SQLAlchemyError

from adapters.bot.container import ServicesScope
from adapters.bot.keyboards import main_menu_keyboard
from adapters.bot.texts import uk
from adapters.settings import settings
from domain.entities import PaymentCompleted, StarsPaymentResult
from domain.exceptions import DatabaseError
from ports.services import PaymentResultQueueInterface

logger = logging.getLogger(__name__)


async def pre_checkout_query(
    query: PreCheckoutQuery,
    services_scope: ServicesScope,
    bot: Bot,
) -> None:
    try:
        async with services_scope() as services:
            error = await services.payment_service.validate_pre_checkout(
                query.invoice_payload,
                query.total_amount,
                query.currency,
                payer_telegram_id=query.from_user.id,
                telegram_bot_id=bot.id,
            )
    except Exception:
        logger.exception("Failed to validate Stars pre-checkout query id=%s", query.id)
        error = uk.pre_checkout_error_text()
    await query.answer(ok=error is None, error_message=error)


def _is_retryable_payment_error(exc: Exception) -> bool:
    return isinstance(
        exc, (DatabaseError, SQLAlchemyError, TimeoutError, ConnectionError)
    )


async def _handle_payment_with_retry(
    services_scope: ServicesScope,
    result: StarsPaymentResult,
) -> PaymentCompleted | None:
    bot_settings = settings.TELEGRAM_BOT_SETTINGS
    attempts = max(1, bot_settings.TELEGRAM_BOT_PAYMENT_RETRY_ATTEMPTS)
    delay = bot_settings.TELEGRAM_BOT_PAYMENT_RETRY_BASE_DELAY_SECONDS
    for attempt in range(1, attempts + 1):
        try:
            async with services_scope() as services:
                return await services.payment_service.handle_successful_payment(result)
        except Exception as exc:
            if attempt >= attempts or not _is_retryable_payment_error(exc):
                raise
            logger.warning(
                "Retrying Stars payment charge=%s attempt=%d/%d error=%s",
                result.telegram_payment_charge_id,
                attempt,
                attempts,
                exc,
            )
            if delay > 0:
                await asyncio.sleep(delay)
            delay *= 2
    raise AssertionError("unreachable")


async def successful_payment_message(
    message: Message,
    services_scope: ServicesScope,
    bot: Bot,
    payment_retry_queue: PaymentResultQueueInterface | None = None,
) -> None:
    successful = message.successful_payment
    if successful is None:
        return
    result = StarsPaymentResult(
        payload=successful.invoice_payload,
        telegram_payment_charge_id=successful.telegram_payment_charge_id,
        provider_payment_charge_id=successful.provider_payment_charge_id,
        total_amount=successful.total_amount,
        currency=successful.currency,
        payer_telegram_id=message.from_user.id if message.from_user else None,
        telegram_bot_id=bot.id,
    )
    if payment_retry_queue is not None and result.telegram_payment_charge_id:
        try:
            await payment_retry_queue.enqueue(result)
        except Exception:
            logger.exception(
                "Failed to enqueue Stars payment charge=%s for durable retry",
                result.telegram_payment_charge_id,
            )
    completed = await _handle_payment_with_retry(services_scope, result)
    if payment_retry_queue is not None and result.telegram_payment_charge_id:
        try:
            await payment_retry_queue.acknowledge(result.telegram_payment_charge_id)
        except Exception:
            logger.exception(
                "Failed to acknowledge Stars payment charge=%s",
                result.telegram_payment_charge_id,
            )
    if completed is None:
        return
    await message.answer(
        uk.payment_success_text(completed.credits, completed.balance),
        reply_markup=main_menu_keyboard(),
    )
