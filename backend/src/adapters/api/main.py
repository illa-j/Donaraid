from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from guard import SecurityConfig, SecurityMiddleware
from guard.lifespan import make_lifespan

from adapters.api.routes import (
    admin_router,
    animation_router,
    animation_user_router,
    character_router,
    character_user_router,
    collection_router,
    collection_user_router,
    generation_router,
    generation_user_router,
    live_channel_router,
    live_channel_user_router,
    live_event_router,
    live_event_user_router,
    live_trigger_router,
    live_trigger_user_router,
    overlay_router,
    overlay_user_router,
    payment_router,
    public_router,
    stream_session_router,
    stream_session_user_router,
    transaction_router,
    user_router,
    wallet_router,
)
from adapters.api.security import CSRFMiddleware, build_security_config
from adapters.payments import close_telegram_stars_payments
from adapters.settings import settings

API_PREFIX = "/api/v1"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    await close_telegram_stars_payments()


def create_app(*, security_config: SecurityConfig | None = None) -> FastAPI:
    security_settings = settings.SECURITY_SETTINGS
    if security_config is None and security_settings.SECURITY_ENABLED:
        security_config = build_security_config()
    expose_docs = security_settings.SECURITY_EXPOSE_DOCS
    app_lifespan = make_lifespan(lifespan) if security_config is not None else lifespan
    app = FastAPI(
        title="Donaraid API",
        version="0.1.0",
        lifespan=app_lifespan,
        docs_url="/docs" if expose_docs else None,
        redoc_url="/redoc" if expose_docs else None,
        openapi_url="/openapi.json" if expose_docs else None,
    )
    app.state.security_config = security_config
    app.add_middleware(CSRFMiddleware)
    origins = settings.COOKIE_SETTINGS.frontend_origins
    if origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
            allow_headers=["Content-Type", "X-CSRF-Token"],
        )
    if security_config is not None:
        app.add_middleware(SecurityMiddleware, config=security_config)
    allowed_hosts = security_settings.allowed_hosts
    if allowed_hosts:
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=allowed_hosts,
        )
    routers = [
        admin_router,
        user_router,
        public_router,
        character_user_router,
        animation_user_router,
        collection_user_router,
        generation_user_router,
        live_channel_user_router,
        overlay_user_router,
        stream_session_user_router,
        live_trigger_user_router,
        live_event_user_router,
        character_router,
        animation_router,
        collection_router,
        generation_router,
        wallet_router,
        payment_router,
        transaction_router,
        live_channel_router,
        overlay_router,
        stream_session_router,
        live_trigger_router,
        live_event_router,
    ]
    for router in routers:
        app.include_router(router, prefix=API_PREFIX)
    return app


app = create_app()
