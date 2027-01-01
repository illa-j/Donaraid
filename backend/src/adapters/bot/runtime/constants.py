from aiogram.types import BotCommand

BOT_COMMANDS = [
    BotCommand(command="start", description="Відкрити меню"),
    BotCommand(command="buy", description="Купити кредити"),
    BotCommand(command="wallet", description="Перевірити баланс"),
    BotCommand(command="help", description="Допомога"),
    BotCommand(command="cancel", description="Скасувати дію"),
]

ALLOWED_UPDATES = ["message", "callback_query", "pre_checkout_query"]
