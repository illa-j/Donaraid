from uuid import UUID

from aiogram import Bot
from aiogram.types import CallbackQuery, Message

from adapters.bot.callbacks import BuyCreditsCallback, CancelPendingCallback
from adapters.bot.container import ServicesScope
from adapters.bot.handlers.helpers import send_callback_message
from adapters.bot.keyboards import (
    main_menu_keyboard,
    payment_keyboard,
    pending_payment_keyboard,
)
from adapters.bot.texts import uk
from domain.entities import Payment, User
from domain.exceptions import DomainError, PendingInvoiceExistsError


def _pending_payment_text(payment: Payment) -> str:
    return uk.pending_payment_text(payment.credits, payment.stars_amount)


async def buy_credits_callback(
    callback: CallbackQuery,
    callback_data: BuyCreditsCallback,
    user: User,
    services_scope: ServicesScope,
    bot: Bot,
) -> None:
    await callback.answer()
    try:
        async with services_scope() as services:
            invoice = await services.payment_service.create_stars_invoice(
                user,
                callback_data.credits,
                title=uk.invoice_title(callback_data.credits),
                description=uk.invoice_description(callback_data.credits),
            )
    except PendingInvoiceExistsError:
        try:
            async with services_scope() as services:
                pending = await services.payment_service.get_pending_invoice(user.id)
        except DomainError as exc:
            await send_callback_message(
                callback,
                uk.domain_error_text(exc),
                bot=bot,
                reply_markup=main_menu_keyboard(),
            )
            return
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
    services_scope: ServicesScope,
    bot: Bot,
) -> None:
    await callback.answer()
    try:
        payment_id = UUID(callback_data.payment_id)
        async with services_scope() as services:
            await services.payment_service.cancel_pending(user.id, payment_id)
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


async def cmd_wallet(
    message: Message,
    user: User,
    services_scope: ServicesScope,
) -> None:
    try:
        async with services_scope() as services:
            wallet = await services.wallet_service.get_for_user(user.id)
    except DomainError as exc:
        await message.answer(
            uk.domain_error_text(exc),
            reply_markup=main_menu_keyboard(),
        )
        return
    await message.answer(
        uk.wallet_text(wallet.balance),
        reply_markup=main_menu_keyboard(),
    )


async def wallet_callback(
    callback: CallbackQuery,
    user: User,
    services_scope: ServicesScope,
    bot: Bot,
) -> None:
    await callback.answer()
    try:
        async with services_scope() as services:
            wallet = await services.wallet_service.get_for_user(user.id)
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
    services_scope: ServicesScope,
    bot: Bot,
) -> None:
    await callback.answer()
    try:
        async with services_scope() as services:
            payments = await services.payment_service.list_user_payments(
                user.id, limit=10
            )
    except DomainError as exc:
        await send_callback_message(
            callback,
            uk.domain_error_text(exc),
            bot=bot,
            reply_markup=main_menu_keyboard(),
        )
        return
    text = uk.payments_history_text(payments) if payments else uk.payments_empty_text()
    await send_callback_message(
        callback,
        text,
        bot=bot,
        reply_markup=main_menu_keyboard(),
    )
