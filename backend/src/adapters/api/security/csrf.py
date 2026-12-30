import hmac

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from adapters.api.security.cookies import (
    AUTH_COOKIE_NAMES,
    CSRF_COOKIE,
)

CSRF_HEADER_NAME = "X-CSRF-Token"
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
DEFAULT_EXEMPT_PATHS = frozenset(
    {
        "/api/v1/admins/login",
        "/api/v1/users/auth/telegram",
        "/api/v1/users/auth/google",
        "/api/v1/payments/telegram/webhook",
    }
)


class CSRFMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app,
        *,
        exempt_paths: frozenset[str] = DEFAULT_EXEMPT_PATHS,
    ) -> None:
        super().__init__(app)
        self._exempt_paths = exempt_paths

    async def dispatch(self, request: Request, call_next):
        if request.method in SAFE_METHODS:
            return await call_next(request)

        path = request.url.path.rstrip("/") or "/"
        if path in self._exempt_paths:
            return await call_next(request)

        if not any(
            cookie_name in request.cookies
            for cookie_name in AUTH_COOKIE_NAMES
        ):
            return await call_next(request)

        cookie_token = request.cookies.get(CSRF_COOKIE)
        header_token = request.headers.get(CSRF_HEADER_NAME)
        if (
            not cookie_token
            or not header_token
            or not hmac.compare_digest(cookie_token, header_token)
        ):
            return JSONResponse(
                status_code=403,
                content={"detail": "Invalid CSRF token"},
            )
        return await call_next(request)
