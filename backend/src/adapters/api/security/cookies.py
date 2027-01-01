import secrets
from typing import Literal

from fastapi import Response
from starlette.responses import JSONResponse

from adapters.api.security.constants import (
    ADMIN_ACCESS_COOKIE,
    ADMIN_REFRESH_COOKIE,
    ADMIN_REFRESH_PATH,
    API_COOKIE_PATH,
    CSRF_COOKIE,
    DEFAULT_CSRF_MAX_AGE,
    OAUTH_STATE_COOKIE,
    OAUTH_STATE_MAX_AGE,
    OAUTH_STATE_PATH,
    USER_ACCESS_COOKIE,
    USER_REFRESH_COOKIE,
    USER_REFRESH_PATH,
)
from adapters.settings import CookieSettings
from domain.entities import TokenResponse


class AuthCookieManager:
    def __init__(self, settings: CookieSettings) -> None:
        self.settings = settings

    @property
    def samesite(self) -> Literal["lax", "strict", "none"]:
        return self.settings.COOKIE_SAMESITE

    def _set(
        self,
        response: Response,
        key: str,
        value: str,
        *,
        path: str,
        max_age: int | None,
        httponly: bool = True,
    ) -> None:
        response.set_cookie(
            key=key,
            value=value,
            max_age=max_age,
            path=path,
            domain=self.settings.COOKIE_DOMAIN or None,
            secure=self.settings.COOKIE_SECURE,
            httponly=httponly,
            samesite=self.samesite,
        )

    def _delete(self, response: Response, key: str, *, path: str) -> None:
        response.delete_cookie(
            key=key,
            path=path,
            domain=self.settings.COOKIE_DOMAIN or None,
            secure=self.settings.COOKIE_SECURE,
            httponly=True,
            samesite=self.samesite,
        )

    def _set_csrf_cookie(self, response: Response, max_age: int) -> None:
        self._set(
            response,
            CSRF_COOKIE,
            secrets.token_urlsafe(32),
            path="/",
            max_age=max_age,
            httponly=False,
        )

    def set_oauth_state_cookie(self, response: Response, state: str) -> None:
        self._set(
            response,
            OAUTH_STATE_COOKIE,
            state,
            path=OAUTH_STATE_PATH,
            max_age=OAUTH_STATE_MAX_AGE,
        )

    def clear_oauth_state_cookie(self, response: Response) -> None:
        self._delete(response, OAUTH_STATE_COOKIE, path=OAUTH_STATE_PATH)

    def set_user_cookies(self, response: Response, tokens: TokenResponse) -> None:
        self._set(
            response,
            USER_ACCESS_COOKIE,
            tokens.access_token,
            path=API_COOKIE_PATH,
            max_age=tokens.access_expires_in or None,
        )
        self._set(
            response,
            USER_REFRESH_COOKIE,
            tokens.refresh_token,
            path=USER_REFRESH_PATH,
            max_age=tokens.refresh_expires_in or None,
        )
        self._set_csrf_cookie(
            response,
            tokens.refresh_expires_in or DEFAULT_CSRF_MAX_AGE,
        )

    def set_admin_cookies(self, response: Response, tokens: TokenResponse) -> None:
        self._set(
            response,
            ADMIN_ACCESS_COOKIE,
            tokens.access_token,
            path=API_COOKIE_PATH,
            max_age=tokens.access_expires_in or None,
        )
        self._set(
            response,
            ADMIN_REFRESH_COOKIE,
            tokens.refresh_token,
            path=ADMIN_REFRESH_PATH,
            max_age=tokens.refresh_expires_in or None,
        )
        self._set_csrf_cookie(
            response,
            tokens.refresh_expires_in or DEFAULT_CSRF_MAX_AGE,
        )

    def clear_user_cookies(self, response: Response) -> None:
        self._delete(response, USER_ACCESS_COOKIE, path=API_COOKIE_PATH)
        self._delete(response, USER_REFRESH_COOKIE, path=USER_REFRESH_PATH)

    def clear_admin_cookies(self, response: Response) -> None:
        self._delete(response, ADMIN_ACCESS_COOKIE, path=API_COOKIE_PATH)
        self._delete(response, ADMIN_REFRESH_COOKIE, path=ADMIN_REFRESH_PATH)

    def oauth_state_error(self) -> JSONResponse:
        response = self.error_response(
            status_code=400,
            detail="Invalid OAuth state",
            admin=False,
        )
        self.clear_oauth_state_cookie(response)
        return response

    def error_response(
        self,
        *,
        status_code: int,
        detail: object,
        admin: bool,
    ) -> JSONResponse:
        response = JSONResponse(
            status_code=status_code,
            content={"detail": detail},
        )
        if admin:
            self.clear_admin_cookies(response)
        else:
            self.clear_user_cookies(response)
        response.headers["Cache-Control"] = "no-store"
        return response
