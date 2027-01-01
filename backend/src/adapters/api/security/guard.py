from typing import Any

from fastapi import WebSocket
from guard import SecurityConfig, guard_websocket

from adapters.settings import settings

DEFAULT_ENDPOINT_RATE_LIMITS: dict[str, tuple[int, int]] = {
    "/api/v1/admins/login": (5, 60),
    "/api/v1/admins/refresh": (20, 60),
    "/api/v1/admins/logout": (30, 60),
    "/api/v1/admins/change-password": (5, 300),
    "/api/v1/users/auth/telegram": (10, 60),
    "/api/v1/users/auth/google": (10, 60),
    "/api/v1/users/auth/refresh": (30, 60),
    "/api/v1/users/auth/logout": (30, 60),
    "/api/v1/users/auth/google/start": (30, 60),
    "/api/v1/users/auth/google/callback": (30, 60),
    "/api/v1/users/auth/telegram/start": (30, 60),
    "/api/v1/users/auth/telegram/callback": (30, 60),
    "/api/v1/users/me/link/telegram": (10, 60),
    "/api/v1/users/me/link/google": (10, 60),
    "/api/v1/users/me/payments/stars": (10, 60),
    "/api/v1/users/me/generations/character": (10, 60),
    "/api/v1/users/me/generations": (20, 60),
}


def _security_headers_config() -> dict[str, Any]:
    security = settings.SECURITY_SETTINGS
    hsts: dict[str, Any] = {}
    if security.SECURITY_HSTS_ENABLED:
        hsts = {
            "max_age": 31536000,
            "include_subdomains": True,
            "preload": False,
        }
    csp: dict[str, list[str]] | None = None
    if not security.SECURITY_EXPOSE_DOCS:
        csp = {
            "default-src": ["'none'"],
            "frame-ancestors": ["'none'"],
        }
    return {
        "enabled": True,
        "hsts": hsts,
        "csp": csp,
        "frame_options": "DENY",
        "content_type_options": "nosniff",
        "xss_protection": "0",
        "referrer_policy": "no-referrer",
        "permissions_policy": "geolocation=(), microphone=(), camera=()",
        "custom": {
            "X-Permitted-Cross-Domain-Policies": "none",
        },
    }


def build_security_config() -> SecurityConfig:
    security = settings.SECURITY_SETTINGS
    return SecurityConfig(
        enable_rate_limiting=True,
        rate_limit=security.SECURITY_RATE_LIMIT,
        rate_limit_window=security.SECURITY_RATE_LIMIT_WINDOW,
        endpoint_rate_limits=dict(DEFAULT_ENDPOINT_RATE_LIMITS),
        enable_ip_banning=security.SECURITY_ENABLE_IP_BANNING,
        auto_ban_threshold=security.SECURITY_AUTO_BAN_THRESHOLD,
        auto_ban_duration=security.SECURITY_AUTO_BAN_DURATION,
        enable_penetration_detection=security.SECURITY_ENABLE_PENETRATION_DETECTION,
        passive_mode=security.SECURITY_PASSIVE_MODE,
        enable_redis=security.SECURITY_REDIS_ENABLED,
        redis_url=settings.REDIS_SETTINGS.REDIS_URL,
        redis_prefix="donaraid:guard:",
        redis_fail_open=security.SECURITY_REDIS_FAIL_OPEN,
        fail_secure=security.SECURITY_FAIL_SECURE,
        trusted_proxies=tuple(security.trusted_proxies),
        trusted_proxy_depth=security.SECURITY_TRUSTED_PROXY_DEPTH,
        trust_x_forwarded_proto=security.SECURITY_TRUST_X_FORWARDED_PROTO,
        enforce_https=security.SECURITY_ENFORCE_HTTPS,
        security_headers=_security_headers_config(),
        enable_cors=False,
        exclude_paths=[
            *security.exclude_paths,
            "/api/v1/internal",
        ],
        route_resolution_strict=False,
        enable_agent=False,
    )


async def optional_guard_websocket(websocket: WebSocket) -> None:
    app = websocket.scope.get("app")
    config = getattr(getattr(app, "state", None), "security_config", None)
    if config is None:
        return
    await guard_websocket(websocket)
