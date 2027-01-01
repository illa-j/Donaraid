import logging

from aiogram import Bot
from aiogram.types import ErrorEvent, Message

from adapters.bot.keyboards import main_menu_keyboard
from adapters.bot.texts import uk
from domain.exceptions import DomainError

logger = logging.getLogger(__name__)


async def handle_error(event: ErrorEvent, bot: Bot) -> None:
    exception = event.exception
    if isinstance(exception, DomainError):
        text = uk.domain_error_text(exception)
    else:
        logger.error(
            "Unhandled bot update error update_id=%s",
            event.update.update_id,
            exc_info=(type(exception), exception, exception.__traceback__),
        )
        text = uk.generic_error_text()

    callback = event.update.callback_query
    message: Message | object | None = None
    if callback is not None:
        try:
            await callback.answer()
        except Exception:
            logger.warning(
                "Failed to answer callback query in error handler update_id=%s",
                event.update.update_id,
                exc_info=True,
            )
        message = callback.message
    else:
        message = event.update.message or event.update.edited_message

    if isinstance(message, Message):
        await message.answer(text, reply_markup=main_menu_keyboard())
    elif callback is not None:
        await bot.send_message(
            chat_id=callback.from_user.id,
            text=text,
            reply_markup=main_menu_keyboard(),
        )
