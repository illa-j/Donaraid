import asyncio
import logging
from uuid import UUID

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    Message,
    PreCheckoutQuery,
)
from sqlalchemy.exc import SQLAlchemyError

from adapters.bot.callbacks import (
    BuyCreditsCallback,
    CancelPendingCallback,
    MenuCallback,
)
from adapters.bot.handlers.helpers import send_callback_message
from adapters.bot.keyboards import (
    back_to_menu_keyboard,
    buy_menu_keyboard,
    main_menu_keyboard,
    payment_keyboard,
    pending_payment_keyboard,
)
from adapters.bot.texts import uk
from adapters.settings import settings
from domain.entities import Payment, PaymentCompleted, StarsPaymentResult, User
from domain.exceptions import DatabaseError, DomainError, PendingInvoiceExistsError
from ports.services import (
    PaymentResultQueueInterface,
    PaymentServiceInterface,
    WalletServiceInterface,
)

logger = logging.getLogger(__name__)


def _available_packages(
    payment_service: PaymentServiceInterface,
) -> list[tuple[int, int]]:
    packages: list[tuple[int, int]] = []
    for credits in settings.TELEGRAM_BOT_SETTINGS.credit_packages:
        if payment_service.min_credits <= credits <= payment_service.max_credits:
            packages.append((credits, payment_service.stars_for(credits)))
    return packages


async def _show_buy_menu(
    message: Message,
    payment_service: PaymentServiceInterface,
) -> None:
    packages = _available_packages(payment_service)
    if not packages:
        await message.answer(
            uk.buy_menu_empty_text(),
            reply_markup=back_to_menu_keyboard(),
        )
        return
    await message.answer(
        uk.buy_menu_text(),
        reply_markup=buy_menu_keyboard(packages),
    )


async def cmd_buy(
    message: Message,
    payment_service: PaymentServiceInterface,
) -> None:
    await _show_buy_menu(message, payment_service)


async def buy_menu_callback(
    callback: CallbackQuery,
    payment_service: PaymentServiceInterface,
    bot: Bot,
) -> None:
    await callback.answer()
    message = callback.message
    if isinstance(message, Message):
        await _show_buy_menu(message, payment_service)
    else:
        packages = _available_packages(payment_service)
        if packages:
            await bot.send_message(
                chat_id=callback.from_user.id,
                text=uk.buy_menu_text(),
                reply_markup=buy_menu_keyboard(packages),
            )
        else:
            await bot.send_message(
                chat_id=callback.from_user.id,
                text=uk.buy_menu_empty_text(),
                reply_markup=back_to_menu_keyboard(),
            )


def _pending_payment_text(payment: Payment) -> str:
    return uk.pending_payment_text(payment.credits, payment.stars_amount)


async def buy_credits_callback(
    callback: CallbackQuery,
    callback_data: BuyCreditsCallback,
    user: User,
    payment_service: PaymentServiceInterface,
    bot: Bot,
) -> None:
    await callback.answer()
    try:
        invoice = await payment_service.create_stars_invoice(
            user,
            callback_data.credits,
            title=uk.invoice_title(callback_data.credits),
            description=uk.invoice_description(callback_data.credits),
        )
    except PendingInvoiceExistsError:
        pending = await payment_service.get_pending_invoice(user.id)
        if pending is not None:
            await send_callback_message(
                callback,
                _pending_payment_text(pending),
                bot=bot,
                reply_markup=pending_payment_keyboard(
                    pending.payment_link,
                    str(pending.id),
                ),
            )
            return
        await send_callback_message(
            callback,
            uk.domain_error_text(PendingInvoiceExistsError()),
            bot=bot,
            reply_markup=main_menu_keyboard(),
        )
        return
    except DomainError as exc:
        await send_callback_message(
            callback,
            uk.domain_error_text(exc),
            bot=bot,
            reply_markup=main_menu_keyboard(),
        )
        return

    await send_callback_message(
        callback,
        uk.payment_created_text(invoice.credits, invoice.stars),
        bot=bot,
        reply_markup=payment_keyboard(
            invoice.invoice_link,
            str(invoice.payment_id),
        ),
    )


async def cancel_pending_callback(
    callback: CallbackQuery,
    callback_data: CancelPendingCallback,
    user: User,
    payment_service: PaymentServiceInterface,
    bot: Bot,
) -> None:
    await callback.answer()
    try:
        payment_id = UUID(callback_data.payment_id)
        await payment_service.cancel_pending(user.id, payment_id)
    except ValueError:
        await send_callback_message(
            callback,
            uk.invalid_payment_text(),
            bot=bot,
            reply_markup=main_menu_keyboard(),
        )
        return
    except DomainError as exc:
        await send_callback_message(
            callback,
            uk.domain_error_text(exc),
            bot=bot,
            reply_markup=main_menu_keyboard(),
        )
        return
    await send_callback_message(
        callback,
        uk.payment_cancelled_text(),
        bot=bot,
        reply_markup=main_menu_keyboard(),
    )


async def wallet_callback(
    callback: CallbackQuery,
    user: User,
    wallet_service: WalletServiceInterface,
    bot: Bot,
) -> None:
    await callback.answer()
    try:
        wallet = await wallet_service.get_for_user(user.id)
    except DomainError as exc:
        await send_callback_message(
            callback,
            uk.domain_error_text(exc),
            bot=bot,
            reply_markup=main_menu_keyboard(),
        )
        return
    await send_callback_message(
        callback,
        uk.wallet_text(wallet.balance),
        bot=bot,
        reply_markup=main_menu_keyboard(),
    )


async def payments_callback(
    callback: CallbackQuery,
    user: User,
    payment_service: PaymentServiceInterface,
    bot: Bot,
) -> None:
    await callback.answer()
    payments = await payment_service.list_user_payments(user.id, limit=10)
    text = uk.payments_history_text(payments) if payments else uk.payments_empty_text()
    await send_callback_message(
        callback,
        text,
        bot=bot,
        reply_markup=main_menu_keyboard(),
    )


async def pre_checkout_query(
    query: PreCheckoutQuery,
    payment_service: PaymentServiceInterface,
    bot: Bot,
) -> None:
    try:
        error = await payment_service.validate_pre_checkout(
            query.invoice_payload,
            query.total_amount,
            query.currency,
            payer_telegram_id=query.from_user.id,
            telegram_bot_id=bot.id,
        )
    except Exception:
        error = uk.pre_checkout_error_text()
    await query.answer(ok=error is None, error_message=error)


def _is_retryable_payment_error(exc: Exception) -> bool:
    return isinstance(
        exc, (DatabaseError, SQLAlchemyError, TimeoutError, ConnectionError)
    )


async def _handle_payment_with_retry(
    payment_service: PaymentServiceInterface,
    result: StarsPaymentResult,
) -> PaymentCompleted | None:
    bot_settings = settings.TELEGRAM_BOT_SETTINGS
    attempts = max(1, bot_settings.TELEGRAM_BOT_PAYMENT_RETRY_ATTEMPTS)
    delay = bot_settings.TELEGRAM_BOT_PAYMENT_RETRY_BASE_DELAY_SECONDS
    for attempt in range(1, attempts + 1):
        try:
            return await payment_service.handle_successful_payment(result)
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
    payment_service: PaymentServiceInterface,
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
    completed = await _handle_payment_with_retry(payment_service, result)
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


def create_payments_router() -> Router:
    router = Router(name="payments")
    router.message.register(cmd_buy, Command("buy"))
    router.callback_query.register(
        buy_menu_callback,
        MenuCallback.filter(F.action == "buy"),
    )
    router.callback_query.register(
        wallet_callback,
        MenuCallback.filter(F.action == "wallet"),
    )
    router.callback_query.register(
        payments_callback,
        MenuCallback.filter(F.action == "payments"),
    )
    router.callback_query.register(
        buy_credits_callback,
        BuyCreditsCallback.filter(),
    )
    router.callback_query.register(
        cancel_pending_callback,
        CancelPendingCallback.filter(),
    )
    router.pre_checkout_query.register(pre_checkout_query)
    router.message.register(
        successful_payment_message,
        F.successful_payment,
    )
    return router
