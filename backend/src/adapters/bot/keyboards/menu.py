from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from adapters.bot.callbacks import (
    BuyCreditsCallback,
    CancelPendingCallback,
    MenuCallback,
    ProfileCallback,
)


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="💳 Купити кредити",
                    callback_data=MenuCallback(action="buy").pack(),
                )
            ],
            [
                InlineKeyboardButton(
                    text="👛 Гаманець",
                    callback_data=MenuCallback(action="wallet").pack(),
                ),
                InlineKeyboardButton(
                    text="🧾 Платежі",
                    callback_data=MenuCallback(action="payments").pack(),
                ),
            ],
            [
                InlineKeyboardButton(
                    text="👤 Профіль",
                    callback_data=MenuCallback(action="profile").pack(),
                ),
                InlineKeyboardButton(
                    text="ℹ️ Допомога",
                    callback_data=MenuCallback(action="help").pack(),
                ),
            ],
        ]
    )


def buy_menu_keyboard(packages: list[tuple[int, int]]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for credits, stars in packages:
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{credits} кредитів — {stars} ⭐",
                    callback_data=BuyCreditsCallback(credits=credits).pack(),
                )
            ]
        )
    rows.append(
        [
            InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data=MenuCallback(action="menu").pack(),
            )
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def payment_keyboard(invoice_link: str, payment_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⭐ Оплатити", url=invoice_link)],
            [
                InlineKeyboardButton(
                    text="Скасувати",
                    callback_data=CancelPendingCallback(payment_id=payment_id).pack(),
                )
            ],
        ]
    )


def pending_payment_keyboard(
    payment_link: str | None, payment_id: str
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    if payment_link:
        rows.append([InlineKeyboardButton(text="⭐ Оплатити", url=payment_link)])
    rows.append(
        [
            InlineKeyboardButton(
                text="Скасувати",
                callback_data=CancelPendingCallback(payment_id=payment_id).pack(),
            )
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def profile_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✏️ Змінити ім'я",
                    callback_data=ProfileCallback(action="edit_name").pack(),
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅️ Назад",
                    callback_data=MenuCallback(action="menu").pack(),
                )
            ],
        ]
    )


def back_to_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⬅️ Назад",
                    callback_data=MenuCallback(action="menu").pack(),
                )
            ]
        ]
    )
