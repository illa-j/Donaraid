from aiogram import Bot
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message


async def send_callback_message(
    callback: CallbackQuery,
    text: str,
    *,
    bot: Bot,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> None:
    message = callback.message
    if isinstance(message, Message):
        await message.answer(text, reply_markup=reply_markup)
    else:
        await bot.send_message(
            chat_id=callback.from_user.id,
            text=text,
            reply_markup=reply_markup,
        )
