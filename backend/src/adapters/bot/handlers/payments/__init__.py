from aiogram import F, Router
from aiogram.filters import Command

from adapters.bot.callbacks import (
    BuyCreditsCallback,
    CancelPendingCallback,
    MenuCallback,
)
from adapters.bot.handlers.payments.invoices import (
    buy_credits_callback,
    cancel_pending_callback,
    cmd_wallet,
    payments_callback,
    wallet_callback,
)
from adapters.bot.handlers.payments.menu import (
    buy_menu_callback,
    cmd_buy,
)
from adapters.bot.handlers.payments.successful import (
    pre_checkout_query,
    successful_payment_message,
)

__all__ = [
    "buy_credits_callback",
    "buy_menu_callback",
    "cancel_pending_callback",
    "cmd_buy",
    "cmd_wallet",
    "create_payments_router",
    "payments_callback",
    "pre_checkout_query",
    "successful_payment_message",
    "wallet_callback",
]


def create_payments_router() -> Router:
    router = Router(name="payments")
    router.message.register(cmd_buy, Command("buy"))
    router.message.register(cmd_wallet, Command("wallet"))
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
