import pytest
from fastapi import Response
from pydantic import ValidationError

from adapters.api.security import (
    ADMIN_ACCESS_COOKIE,
    ADMIN_REFRESH_COOKIE,
    API_COOKIE_PATH,
    CSRF_COOKIE,
    USER_ACCESS_COOKIE,
    USER_REFRESH_COOKIE,
    AuthCookieManager,
)
from adapters.settings.cookies import CookieSettings
from domain.entities import TokenResponse


def _cookie_headers(response: Response) -> dict[str, str]:
    result: dict[str, str] = {}
    for header in response.headers.getlist("set-cookie"):
        name = header.split("=", 1)[0]
        result[name] = header
    return result


def _tokens() -> TokenResponse:
    return TokenResponse(
        access_token="access-token",
        refresh_token="refresh-token",
        access_expires_in=3600,
        refresh_expires_in=604800,
    )


def test_cookie_settings_validation_and_origins() -> None:
    settings = CookieSettings(
        _env_file=None,
        COOKIE_SECURE=True,
        COOKIE_SAMESITE="strict",
        FRONTEND_ORIGINS="https://app.example, https://admin.example",
    )
    assert settings.frontend_origins == [
        "https://app.example",
        "https://admin.example",
    ]
    with pytest.raises(ValidationError):
        CookieSettings(
            _env_file=None,
            COOKIE_SECURE=False,
            COOKIE_SAMESITE="none",
        )


def test_user_and_admin_cookies_flags_and_paths() -> None:
    settings = CookieSettings(
        _env_file=None,
        COOKIE_SECURE=True,
        COOKIE_SAMESITE="strict",
        COOKIE_DOMAIN="example.com",
    )
    manager = AuthCookieManager(settings)
    response = Response()
    manager.set_user_cookies(response, _tokens())
    headers = _cookie_headers(response)

    assert set(headers) == {
        USER_ACCESS_COOKIE,
        USER_REFRESH_COOKIE,
        CSRF_COOKIE,
    }
    access = headers[USER_ACCESS_COOKIE]
    assert "HttpOnly" in access
    assert "Secure" in access
    assert "SameSite=strict" in access
    assert f"Path={API_COOKIE_PATH}" in access
    assert "Max-Age=3600" in access
    assert "Domain=example.com" in access

    refresh = headers[USER_REFRESH_COOKIE]
    assert "HttpOnly" in refresh
    assert "Path=/api/v1/users/auth" in refresh
    assert "Max-Age=604800" in refresh

    csrf = headers[CSRF_COOKIE]
    assert "HttpOnly" not in csrf
    assert "Secure" in csrf
    assert "Path=/" in csrf


def test_admin_cookies_use_separate_names_and_tokens_are_absent_from_body() -> None:
    manager = AuthCookieManager(CookieSettings(_env_file=None))
    response = Response()
    manager.set_admin_cookies(response, _tokens())
    headers = _cookie_headers(response)

    assert set(headers) == {
        ADMIN_ACCESS_COOKIE,
        ADMIN_REFRESH_COOKIE,
        CSRF_COOKIE,
    }
    assert "Path=/api/v1/admins" in headers[ADMIN_REFRESH_COOKIE]
    assert "access-token" not in response.body.decode()
    assert "refresh-token" not in response.body.decode()


def test_cookie_clear_and_error_response() -> None:
    manager = AuthCookieManager(CookieSettings(_env_file=None))
    clear_user = Response()
    manager.clear_user_cookies(clear_user)
    headers = _cookie_headers(clear_user)
    assert set(headers) == {USER_ACCESS_COOKIE, USER_REFRESH_COOKIE}
    assert all("Max-Age=0" in header for header in headers.values())

    clear_admin = Response()
    manager.clear_admin_cookies(clear_admin)
    headers = _cookie_headers(clear_admin)
    assert set(headers) == {ADMIN_ACCESS_COOKIE, ADMIN_REFRESH_COOKIE}
    assert all("Max-Age=0" in header for header in headers.values())

    error = manager.error_response(
        status_code=401, detail="Expired", admin=True
    )
    assert error.status_code == 401
    assert error.body == b'{"detail":"Expired"}'
    assert error.headers["cache-control"] == "no-store"
    set_cookies = error.headers.getlist("set-cookie")
    assert any(
        header.startswith(ADMIN_ACCESS_COOKIE)
        for header in set_cookies
    )
    assert any(
        header.startswith(ADMIN_REFRESH_COOKIE)
        for header in set_cookies
    )
    assert all("Max-Age=0" in header for header in set_cookies)
