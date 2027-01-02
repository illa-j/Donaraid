# ruff: noqa: I001
from adapters.api.routes.crud import (
    create_crud_router,
    create_read_only_crud_router,
    create_user_crud_router,
    domain_error_to_http,
)
from adapters.api.routes.admin import router as admin_router
from adapters.api.routes.animation import (
    router as animation_router,
    user_router as animation_user_router,
)
from adapters.api.routes.character import (
    router as character_router,
    user_router as character_user_router,
)
from adapters.api.routes.collection import (
    router as collection_router,
    user_router as collection_user_router,
)
from adapters.api.routes.generation import (
    options_router as generation_options_router,
    router as generation_router,
    user_router as generation_user_router,
)
from adapters.api.routes.generation_result import router as generation_internal_router
from adapters.api.routes.live_channel import (
    router as live_channel_router,
    user_router as live_channel_user_router,
)
from adapters.api.routes.live_event import (
    router as live_event_router,
    user_router as live_event_user_router,
)
from adapters.api.routes.live_extension import (
    public_router as live_extension_public_router,
    user_router as live_extension_user_router,
)
from adapters.api.routes.live_ingest import router as live_ingest_router
from adapters.api.routes.live_trigger import (
    router as live_trigger_router,
    user_router as live_trigger_user_router,
)
from adapters.api.routes.overlay import (
    router as overlay_router,
    user_router as overlay_user_router,
)
from adapters.api.routes.payment import router as payment_router
from adapters.api.routes.public import router as public_router
from adapters.api.routes.transaction import router as transaction_router
from adapters.api.routes.user import router as user_router
from adapters.api.routes.wallet import router as wallet_router

__all__ = [
    "admin_router",
    "animation_router",
    "animation_user_router",
    "character_router",
    "character_user_router",
    "collection_router",
    "collection_user_router",
    "create_crud_router",
    "create_read_only_crud_router",
    "create_user_crud_router",
    "domain_error_to_http",
    "generation_internal_router",
    "generation_options_router",
    "generation_router",
    "generation_user_router",
    "live_channel_router",
    "live_channel_user_router",
    "live_event_router",
    "live_event_user_router",
    "live_extension_public_router",
    "live_extension_user_router",
    "live_ingest_router",
    "live_trigger_router",
    "live_trigger_user_router",
    "overlay_router",
    "overlay_user_router",
    "payment_router",
    "public_router",
    "transaction_router",
    "user_router",
    "wallet_router",
]
