from aiogram.filters.callback_data import CallbackData


class MenuCallback(CallbackData, prefix="menu"):
    action: str


class BuyCreditsCallback(CallbackData, prefix="buy"):
    credits: int


class CancelPendingCallback(CallbackData, prefix="cancel_pending"):
    payment_id: str


class ProfileCallback(CallbackData, prefix="profile"):
    action: str
