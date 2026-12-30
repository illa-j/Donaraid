from adapters.bot.handlers.common import create_common_router
from adapters.bot.handlers.payments import create_payments_router
from adapters.bot.handlers.profile import create_profile_router

__all__ = [
    "create_common_router",
    "create_payments_router",
    "create_profile_router",
]
