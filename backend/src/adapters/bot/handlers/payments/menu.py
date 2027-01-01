from dataclasses import dataclass

from aiogram import Bot
from aiogram.types import CallbackQuery, Message

from adapters.bot.container import ServicesScope
from adapters.bot.keyboards import back_to_menu_keyboard, buy_menu_keyboard
from adapters.bot.texts import uk
from adapters.settings import settings


@dataclass(frozen=True)
class BuyPackage:
    credits: int
    stars: int


async def load_packages(services_scope: ServicesScope) -> list[BuyPackage]:
    async with services_scope() as services:
        payment_service = services.payment_service
        return [
            BuyPackage(
                credits=credits,
                stars=payment_service.stars_for(credits),
            )
            for credits in settings.TELEGRAM_BOT_SETTINGS.credit_packages
            if payment_service.min_credits <= credits <= payment_service.max_credits
        ]


def _keyboard(packages: list[BuyPackage]):
    if not packages:
        return back_to_menu_keyboard()
    return buy_menu_keyboard([(item.credits, item.stars) for item in packages])


def _text(packages: list[BuyPackage]) -> str:
    return uk.buy_menu_text() if packages else uk.buy_menu_empty_text()


async def show_buy_menu(message: Message, packages: list[BuyPackage]) -> None:
    await message.answer(_text(packages), reply_markup=_keyboard(packages))


async def send_buy_menu(bot: Bot, chat_id: int, packages: list[BuyPackage]) -> None:
    await bot.send_message(
        chat_id=chat_id,
        text=_text(packages),
        reply_markup=_keyboard(packages),
    )


async def cmd_buy(message: Message, services_scope: ServicesScope) -> None:
    packages = await load_packages(services_scope)
    await show_buy_menu(message, packages)


async def buy_menu_callback(
    callback: CallbackQuery,
    services_scope: ServicesScope,
    bot: Bot,
) -> None:
    await callback.answer()
    packages = await load_packages(services_scope)
    message = callback.message
    if isinstance(message, Message):
        await show_buy_menu(message, packages)
    else:
        await send_buy_menu(bot, callback.from_user.id, packages)
