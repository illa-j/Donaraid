from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from adapters.bot.callbacks import MenuCallback
from adapters.bot.handlers.helpers import send_callback_message
from adapters.bot.keyboards import main_menu_keyboard
from adapters.bot.texts import uk
from domain.entities import User


async def cmd_start(message: Message, user: User) -> None:
    await message.answer(
        uk.start_text(user.first_name),
        reply_markup=main_menu_keyboard(),
    )


async def cmd_help(message: Message) -> None:
    await message.answer(uk.help_text(), reply_markup=main_menu_keyboard())


async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(uk.main_menu_text(), reply_markup=main_menu_keyboard())


async def help_callback(
    callback: CallbackQuery,
    bot: Bot,
) -> None:
    await callback.answer()
    await send_callback_message(
        callback,
        uk.help_text(),
        bot=bot,
        reply_markup=main_menu_keyboard(),
    )


async def menu_callback(
    callback: CallbackQuery,
    bot: Bot,
) -> None:
    await callback.answer()
    await send_callback_message(
        callback,
        uk.main_menu_text(),
        bot=bot,
        reply_markup=main_menu_keyboard(),
    )


async def unknown_callback(callback: CallbackQuery, bot: Bot) -> None:
    await callback.answer()
    await send_callback_message(
        callback,
        uk.fallback_text(),
        bot=bot,
        reply_markup=main_menu_keyboard(),
    )


async def fallback_message(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        uk.fallback_text(),
        reply_markup=main_menu_keyboard(),
    )


def create_common_router() -> Router:
    router = Router(name="common")
    router.message.register(cmd_start, CommandStart())
    router.message.register(cmd_help, Command("help"))
    router.message.register(cmd_cancel, Command("cancel"))
    router.callback_query.register(
        help_callback,
        MenuCallback.filter(F.action == "help"),
    )
    router.callback_query.register(
        menu_callback,
        MenuCallback.filter(F.action == "menu"),
    )
    router.callback_query.register(unknown_callback)
    router.message.register(fallback_message)
    return router
