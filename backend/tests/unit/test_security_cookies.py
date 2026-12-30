# pyright: reportCallIssue=false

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
from adapters.settings import CookieSettings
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
    assert "donaraid_access=access-token" in access
    assert "HttpOnly" in access
    assert "Secure" in access
    assert "SameSite=strict" in access
    assert f"Path={API_COOKIE_PATH}" in access
    assert "Max-Age=3600" in access
    assert "Domain=example.com" in access

    refresh = headers[USER_REFRESH_COOKIE]
    assert "donaraid_refresh=refresh-token" in refresh
    assert "HttpOnly" in refresh
    assert "Secure" in refresh
    assert "SameSite=strict" in refresh
    assert "Path=/api/v1/users/auth" in refresh
    assert "Max-Age=604800" in refresh
    assert "Domain=example.com" in refresh

    csrf = headers[CSRF_COOKIE]
    csrf_value = csrf.split("=", 1)[1].split(";", 1)[0]
    assert len(csrf_value) >= 40
    assert "HttpOnly" not in csrf
    assert "Secure" in csrf
    assert "SameSite=strict" in csrf
    assert "Path=/" in csrf
    assert "Max-Age=604800" in csrf


def test_admin_cookies_use_separate_names_and_tokens_are_absent_from_body() -> None:
    settings = CookieSettings(
        _env_file=None,
        COOKIE_SECURE=True,
        COOKIE_SAMESITE="strict",
        COOKIE_DOMAIN="example.com",
    )
    manager = AuthCookieManager(settings)
    response = Response()
    manager.set_admin_cookies(response, _tokens())
    headers = _cookie_headers(response)

    assert set(headers) == {
        ADMIN_ACCESS_COOKIE,
        ADMIN_REFRESH_COOKIE,
        CSRF_COOKIE,
    }
    access = headers[ADMIN_ACCESS_COOKIE]
    assert "donaraid_admin_access=access-token" in access
    assert "HttpOnly" in access
    assert "Secure" in access
    assert "SameSite=strict" in access
    assert f"Path={API_COOKIE_PATH}" in access
    assert "Max-Age=3600" in access
    assert "Domain=example.com" in access
    refresh = headers[ADMIN_REFRESH_COOKIE]
    assert "donaraid_admin_refresh=refresh-token" in refresh
    assert "HttpOnly" in refresh
    assert "Path=/api/v1/admins" in refresh
    assert "Max-Age=604800" in refresh
    assert "Domain=example.com" in refresh
    assert "HttpOnly" not in headers[CSRF_COOKIE]
    assert "Max-Age=604800" in headers[CSRF_COOKIE]
    assert "access-token" not in bytes(response.body).decode()
    assert "refresh-token" not in bytes(response.body).decode()


def test_cookie_clear_and_error_response() -> None:
    settings = CookieSettings(
        _env_file=None,
        COOKIE_SECURE=True,
        COOKIE_SAMESITE="strict",
        COOKIE_DOMAIN="example.com",
    )
    manager = AuthCookieManager(settings)
    clear_user = Response()
    manager.clear_user_cookies(clear_user)
    headers = _cookie_headers(clear_user)
    assert set(headers) == {USER_ACCESS_COOKIE, USER_REFRESH_COOKIE}
    assert all("Max-Age=0" in header for header in headers.values())
    assert all("HttpOnly" in header for header in headers.values())
    assert all("Secure" in header for header in headers.values())
    assert all("SameSite=strict" in header for header in headers.values())
    assert all("Domain=example.com" in header for header in headers.values())
    assert f"Path={API_COOKIE_PATH}" in headers[USER_ACCESS_COOKIE]
    assert "Path=/api/v1/users/auth" in headers[USER_REFRESH_COOKIE]

    clear_admin = Response()
    manager.clear_admin_cookies(clear_admin)
    headers = _cookie_headers(clear_admin)
    assert set(headers) == {ADMIN_ACCESS_COOKIE, ADMIN_REFRESH_COOKIE}
    assert all("Max-Age=0" in header for header in headers.values())
    assert all("HttpOnly" in header for header in headers.values())
    assert all("Secure" in header for header in headers.values())
    assert all("SameSite=strict" in header for header in headers.values())
    assert all("Domain=example.com" in header for header in headers.values())
    assert f"Path={API_COOKIE_PATH}" in headers[ADMIN_ACCESS_COOKIE]
    assert "Path=/api/v1/admins" in headers[ADMIN_REFRESH_COOKIE]

    error = manager.error_response(status_code=401, detail="Expired", admin=True)
    assert error.status_code == 401
    assert error.body == b'{"detail":"Expired"}'
    assert error.headers["cache-control"] == "no-store"
    set_cookies = error.headers.getlist("set-cookie")
    assert any(header.startswith(ADMIN_ACCESS_COOKIE) for header in set_cookies)
    assert any(header.startswith(ADMIN_REFRESH_COOKIE) for header in set_cookies)
    assert all("Max-Age=0" in header for header in set_cookies)

    user_error = manager.error_response(
        status_code=403, detail="Forbidden", admin=False
    )
    assert user_error.status_code == 403
    assert user_error.body == b'{"detail":"Forbidden"}'
    assert user_error.headers["cache-control"] == "no-store"
    user_cookies = user_error.headers.getlist("set-cookie")
    assert any(header.startswith(USER_ACCESS_COOKIE) for header in user_cookies)
    assert any(header.startswith(USER_REFRESH_COOKIE) for header in user_cookies)
    assert all("Max-Age=0" in header for header in user_cookies)


def test_oauth_state_cookie_and_csrf_fallback() -> None:
    settings = CookieSettings(
        _env_file=None,
        COOKIE_SECURE=True,
        COOKIE_SAMESITE="lax",
        COOKIE_DOMAIN="example.com",
    )
    manager = AuthCookieManager(settings)

    state_response = Response()
    manager.set_oauth_state_cookie(state_response, "state-1")
    state_headers = _cookie_headers(state_response)
    assert "donaraid_oauth_state=state-1" in state_headers["donaraid_oauth_state"]
    assert "Path=/api/v1/users/auth" in state_headers["donaraid_oauth_state"]
    assert "Max-Age=600" in state_headers["donaraid_oauth_state"]
    assert "HttpOnly" in state_headers["donaraid_oauth_state"]
    assert "Domain=example.com" in state_headers["donaraid_oauth_state"]

    clear_state = Response()
    manager.clear_oauth_state_cookie(clear_state)
    clear_headers = _cookie_headers(clear_state)
    assert "Max-Age=0" in clear_headers["donaraid_oauth_state"]
    assert "Path=/api/v1/users/auth" in clear_headers["donaraid_oauth_state"]

    tokens = TokenResponse(
        access_token="access",
        refresh_token="refresh",
        access_expires_in=0,
        refresh_expires_in=0,
    )
    first = Response()
    second = Response()
    manager.set_user_cookies(first, tokens)
    manager.set_user_cookies(second, tokens)
    first_headers = _cookie_headers(first)
    second_headers = _cookie_headers(second)
    assert "Max-Age=604800" in first_headers[CSRF_COOKIE]
    assert "HttpOnly" not in first_headers[CSRF_COOKIE]
    assert "Max-Age=" not in first_headers[USER_ACCESS_COOKIE]
    assert "Max-Age=" not in first_headers[USER_REFRESH_COOKIE]
    csrf_first = first_headers[CSRF_COOKIE].split("=", 1)[1].split(";", 1)[0]
    csrf_second = second_headers[CSRF_COOKIE].split("=", 1)[1].split(";", 1)[0]
    assert csrf_first != csrf_second
