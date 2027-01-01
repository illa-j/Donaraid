from aiogram import Bot, F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from adapters.bot.callbacks import MenuCallback, ProfileCallback
from adapters.bot.container import ServicesScope
from adapters.bot.handlers.helpers import send_callback_message
from adapters.bot.keyboards import (
    back_to_menu_keyboard,
    main_menu_keyboard,
    profile_keyboard,
)
from adapters.bot.states import ProfileStates
from adapters.bot.texts import uk
from domain.entities import User
from domain.exceptions import DomainError


async def profile_callback(
    callback: CallbackQuery,
    user: User,
    bot: Bot,
) -> None:
    await callback.answer()
    await send_callback_message(
        callback,
        uk.profile_text(user),
        bot=bot,
        reply_markup=profile_keyboard(),
    )


async def edit_name_callback(
    callback: CallbackQuery,
    state: FSMContext,
    bot: Bot,
) -> None:
    await callback.answer()
    await state.set_state(ProfileStates.waiting_first_name)
    await send_callback_message(
        callback,
        uk.ask_first_name_text(),
        bot=bot,
        reply_markup=back_to_menu_keyboard(),
    )


async def save_first_name(
    message: Message,
    user: User,
    services_scope: ServicesScope,
    state: FSMContext,
) -> None:
    text = (message.text or "").strip()
    if text.startswith("/"):
        await state.clear()
        await message.answer(uk.main_menu_text(), reply_markup=main_menu_keyboard())
        return
    if not text or len(text) > 255:
        await message.answer(uk.invalid_first_name_text())
        return
    try:
        async with services_scope() as services:
            updated = await services.user_service.update_profile(
                user.id, first_name=text
            )
    except DomainError as exc:
        await message.answer(uk.domain_error_text(exc))
        return
    await state.clear()
    await message.answer(
        uk.first_name_updated_text(updated.first_name),
        reply_markup=main_menu_keyboard(),
    )


def create_profile_router() -> Router:
    router = Router(name="profile")
    router.callback_query.register(
        profile_callback,
        MenuCallback.filter(F.action == "profile"),
    )
    router.callback_query.register(
        edit_name_callback,
        ProfileCallback.filter(F.action == "edit_name"),
    )
    router.message.register(
        save_first_name,
        StateFilter(ProfileStates.waiting_first_name),
    )
    return router
