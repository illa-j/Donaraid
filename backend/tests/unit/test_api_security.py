# pyright: reportCallIssue=false

import httpx
import pytest
from fastapi import FastAPI
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from guard import SecurityConfig, SecurityMiddleware
from pydantic import ValidationError

from adapters.api.main import create_app
from adapters.api.security import build_security_config
from adapters.settings import SecuritySettings, settings


def _minimal_app(config: SecurityConfig) -> FastAPI:
    app = FastAPI()
    app.add_middleware(SecurityMiddleware, config=config)

    @app.get("/ping")
    async def ping():
        return {"ok": True}

    @app.post("/api/v1/users/auth/telegram")
    async def auth_telegram():
        return {"ok": True}

    return app


def _test_config(**overrides) -> SecurityConfig:
    values = {
        "enable_rate_limiting": True,
        "rate_limit": 100,
        "rate_limit_window": 60,
        "enable_ip_banning": False,
        "enable_penetration_detection": False,
        "enable_redis": False,
        "passive_mode": False,
        "exclude_paths": [],
        "security_headers": {
            "enabled": True,
            "hsts": {},
            "csp": {
                "default-src": ["'none'"],
                "frame-ancestors": ["'none'"],
            },
            "frame_options": "DENY",
            "content_type_options": "nosniff",
            "xss_protection": "0",
            "referrer_policy": "no-referrer",
            "permissions_policy": "geolocation=(), microphone=(), camera=()",
            "custom": {"X-Permitted-Cross-Domain-Policies": "none"},
        },
    }
    values.update(overrides)
    return SecurityConfig(**values)


def test_security_settings_and_builder(monkeypatch) -> None:
    config = SecuritySettings(
        _env_file=None,
        SECURITY_TRUSTED_PROXIES="127.0.0.1, 10.0.0.0/8",
        SECURITY_ALLOWED_HOSTS="api.example.com, localhost",
        SECURITY_EXCLUDE_PATHS="/docs, /health",
    )
    assert config.trusted_proxies == ["127.0.0.1", "10.0.0.0/8"]
    assert config.allowed_hosts == ["api.example.com", "localhost"]
    assert config.exclude_paths == ["/docs", "/health"]
    with pytest.raises(ValidationError):
        SecuritySettings(_env_file=None, SECURITY_RATE_LIMIT=0)

    monkeypatch.setattr(
        settings.SECURITY_SETTINGS,
        "SECURITY_TRUSTED_PROXIES",
        "127.0.0.1",
    )
    monkeypatch.setattr(
        settings.SECURITY_SETTINGS,
        "SECURITY_HSTS_ENABLED",
        True,
    )
    monkeypatch.setattr(
        settings.SECURITY_SETTINGS,
        "SECURITY_EXPOSE_DOCS",
        False,
    )
    built = build_security_config()
    assert built.trusted_proxies == ("127.0.0.1",)
    assert built.redis_prefix == "donaraid:guard:"
    assert built.enable_cors is False
    assert built.route_resolution_strict is False
    assert built.enable_agent is False
    assert built.endpoint_rate_limits["/api/v1/admins/login"] == (5, 60)
    assert built.security_headers is not None
    assert built.security_headers["hsts"]["max_age"] == 31536000


async def test_guard_rate_limit_and_security_headers() -> None:
    app = _minimal_app(_test_config(rate_limit=2))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app, client=("198.51.100.10", 123)),
        base_url="http://test",
    ) as client:
        first = await client.get("/ping")
        assert first.status_code == 200
        assert first.headers["x-content-type-options"] == "nosniff"
        assert first.headers["x-frame-options"] == "DENY"
        assert first.headers["referrer-policy"] == "no-referrer"
        assert "default-src 'none'" in first.headers["content-security-policy"]
        assert first.headers["x-permitted-cross-domain-policies"] == "none"

        second = await client.get("/ping")
        assert second.status_code == 200

        blocked = await client.get("/ping")
        assert blocked.status_code == 429
        assert "retry-after" in blocked.headers


async def test_guard_endpoint_rate_limit_uses_route_path() -> None:
    app = _minimal_app(
        _test_config(
            endpoint_rate_limits={"/api/v1/users/auth/telegram": (2, 60)},
        )
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app, client=("198.51.100.11", 123)),
        base_url="http://test",
    ) as client:
        assert (await client.post("/api/v1/users/auth/telegram")).status_code == 200
        assert (await client.post("/api/v1/users/auth/telegram")).status_code == 200
        assert (await client.post("/api/v1/users/auth/telegram")).status_code == 429
        assert (await client.get("/ping")).status_code == 200


async def test_guard_trusted_proxy_separates_client_ips() -> None:
    app = _minimal_app(
        _test_config(
            rate_limit=1,
            trusted_proxies=("127.0.0.1",),
            trusted_proxy_depth=1,
        )
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        first = await client.get("/ping", headers={"X-Forwarded-For": "198.51.100.1"})
        assert first.status_code == 200
        again = await client.get("/ping", headers={"X-Forwarded-For": "198.51.100.1"})
        assert again.status_code == 429
        other = await client.get("/ping", headers={"X-Forwarded-For": "198.51.100.2"})
        assert other.status_code == 200


async def test_guard_ignores_forwarded_for_without_trusted_proxy() -> None:
    app = _minimal_app(_test_config(rate_limit=1))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app, client=("127.0.0.2", 123)),
        base_url="http://test",
    ) as client:
        first = await client.get("/ping", headers={"X-Forwarded-For": "198.51.100.1"})
        assert first.status_code == 200
        spoofed = await client.get("/ping", headers={"X-Forwarded-For": "198.51.100.2"})
        assert spoofed.status_code == 429


def test_create_app_wires_guard_trusted_host_and_docs(monkeypatch) -> None:
    monkeypatch.setattr(settings.SECURITY_SETTINGS, "SECURITY_EXPOSE_DOCS", False)
    config = _test_config(
        security_headers=None,
    )
    app = create_app(security_config=config)
    assert app.state.security_config is config
    assert app.docs_url is None
    assert app.redoc_url is None
    assert app.openapi_url is None
    assert any(
        middleware.cls is SecurityMiddleware for middleware in app.user_middleware
    )
    assert any(
        middleware.cls is TrustedHostMiddleware for middleware in app.user_middleware
    )

    monkeypatch.setattr(settings.SECURITY_SETTINGS, "SECURITY_EXPOSE_DOCS", True)
    docs_app = create_app(security_config=config)
    assert docs_app.docs_url == "/docs"
    assert docs_app.openapi_url == "/openapi.json"


async def test_trusted_host_rejects_unknown_host(monkeypatch) -> None:
    monkeypatch.setattr(settings.SECURITY_SETTINGS, "SECURITY_EXPOSE_DOCS", False)
    app = create_app(security_config=_test_config(security_headers=None))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get(
            "/api/v1/public/characters",
            headers={"Host": "evil.example"},
        )
        assert response.status_code == 400


async def test_create_app_lifespan_with_guard(monkeypatch) -> None:
    monkeypatch.setattr(settings.SECURITY_SETTINGS, "SECURITY_EXPOSE_DOCS", False)
    app = create_app(security_config=_test_config(security_headers=None))
    async with app.router.lifespan_context(app):
        pass
