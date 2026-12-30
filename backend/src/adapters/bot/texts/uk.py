import html
from datetime import datetime

from domain.entities import Payment, User
from domain.enums import PaymentStatus
from domain.exceptions import (
    AccountBlockedError,
    DomainError,
    PaymentProviderError,
    PendingInvoiceExistsError,
    ValidationError,
)

_STATUS_LABELS = {
    PaymentStatus.PENDING: "очікує оплати",
    PaymentStatus.COMPLETED: "оплачено",
    PaymentStatus.FAILED: "помилка",
    PaymentStatus.REFUNDED: "повернено",
    PaymentStatus.CANCELLED: "скасовано",
}


def escape(value: str) -> str:
    return html.escape(value)


def start_text(first_name: str) -> str:
    return (
        f"Привіт, <b>{escape(first_name)}</b>! 👋\n\n"
        "Це офіційний бот Donaraid. Тут можна поповнити баланс кредитів "
        "через Telegram Stars та керувати своїм гаманцем."
    )


def main_menu_text() -> str:
    return "Оберіть дію в меню:"


def help_text() -> str:
    return (
        "<b>Допомога</b>\n\n"
        "• /start — відкрити меню\n"
        "• /buy — купити кредити\n"
        "• /wallet — перевірити баланс\n"
        "• /cancel — скасувати поточну дію\n\n"
        "Кредити використовуються для генерації персонажів та анімацій."
    )


def buy_menu_text() -> str:
    return (
        "<b>Поповнення балансу</b>\n\n"
        "Оберіть пакет кредитів. Оплата відбувається в Telegram Stars:"
    )


def buy_menu_empty_text() -> str:
    return "Зараз немає доступних пакетів кредитів. Спробуйте пізніше."


def invoice_title(credits: int) -> str:
    return f"{credits} кредитів Donaraid"


def invoice_description(credits: int) -> str:
    return f"Поповнення балансу Donaraid на {credits} кредитів"


def payment_created_text(credits: int, stars: int) -> str:
    return (
        f"Рахунок створено ✅\n\n"
        f"Кредитів: <b>{credits}</b>\n"
        f"До сплати: <b>{stars}</b> ⭐\n\n"
        "Натисніть «Оплатити», щоб перейти до Telegram Stars."
    )


def pending_payment_text(credits: int, stars: int) -> str:
    return (
        "У вас уже є неоплачений рахунок ⏳\n\n"
        f"Кредитів: <b>{credits}</b>\n"
        f"До сплати: <b>{stars}</b> ⭐\n\n"
        "Оплатіть його або скасуйте, щоб створити новий."
    )


def invalid_payment_text() -> str:
    return "Некоректний ідентифікатор платежу."


def payment_cancelled_text() -> str:
    return "Неоплачений рахунок скасовано."


def payment_success_text(credits: int, balance: int) -> str:
    return (
        "Оплату отримано! 🎉\n\n"
        f"Нараховано кредитів: <b>{credits}</b>\n"
        f"Поточний баланс: <b>{balance}</b>"
    )


def wallet_text(balance: int) -> str:
    return f"👛 <b>Ваш гаманець</b>\n\nБаланс: <b>{balance}</b> кредитів"


def payments_empty_text() -> str:
    return "🧾 У вас ще немає платежів."


def _format_date(value: datetime | None) -> str:
    if value is None:
        return "—"
    return value.strftime("%Y-%m-%d %H:%M")


def payments_history_text(payments: list[Payment]) -> str:
    lines = ["🧾 <b>Останні платежі</b>", ""]
    for payment in payments:
        status = _STATUS_LABELS.get(payment.status, payment.status.value)
        created_at = _format_date(payment.created_at)
        lines.append(
            f"• {escape(created_at)} — {payment.credits} кредитів "
            f"({payment.stars_amount} ⭐) — {escape(status)}"
        )
    return "\n".join(lines)


def profile_text(user: User) -> str:
    username = f"@{escape(user.username)}" if user.username else "—"
    return (
        "<b>Ваш профіль</b>\n\n"
        f"Ім'я: <b>{escape(user.first_name)}</b>\n"
        f"Username: {username}\n"
        f"Telegram ID: <code>{user.telegram_id}</code>"
    )


def ask_first_name_text() -> str:
    return "Введіть нове ім'я (від 1 до 255 символів) або натисніть /cancel."


def first_name_updated_text(first_name: str) -> str:
    return f"Ім'я оновлено: <b>{escape(first_name)}</b>"


def invalid_first_name_text() -> str:
    return "Ім'я має містити від 1 до 255 символів."


def pre_checkout_error_text() -> str:
    return "Не вдалося перевірити рахунок. Спробуйте пізніше."


def fallback_text() -> str:
    return "Не розумію команду. Скористайтеся меню нижче."


def generic_error_text() -> str:
    return "Сталася помилка. Спробуйте ще раз трохи пізніше."


def domain_error_text(exc: DomainError) -> str:
    if isinstance(exc, AccountBlockedError):
        return "Ваш акаунт заблоковано. Зверніться до підтримки."
    if isinstance(exc, PendingInvoiceExistsError):
        return "У вас уже є неоплачений рахунок."
    if isinstance(exc, PaymentProviderError):
        return "Не вдалося створити рахунок. Спробуйте пізніше."
    if isinstance(exc, ValidationError):
        return "Некоректні дані. Перевірте введене значення."
    return "Не вдалося виконати операцію. Спробуйте ще раз."
