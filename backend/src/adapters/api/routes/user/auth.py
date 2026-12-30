import hmac
import secrets
from typing import Annotated

from fastapi import (
    APIRouter,
    Cookie,
    Depends,
    Query,
    Request,
    Response,
    status,
)
from fastapi.responses import RedirectResponse

from adapters.api.dependencies import (
    get_cookie_manager,
    get_google_oauth_client,
    get_telegram_oauth_client,
    get_user_service,
)
from adapters.api.routes import domain_error_to_http
from adapters.api.security import (
    OAUTH_STATE_COOKIE,
    USER_REFRESH_COOKIE,
    AuthCookieManager,
)
from adapters.oauth import GoogleOAuthClient, TelegramOAuthClient
from adapters.schemas.api import (
    GoogleAuthSchema,
    TelegramAuthSchema,
)
from adapters.settings import settings
from domain.exceptions import DomainError
from ports.services import (
    UserServiceInterface,
)

router = APIRouter(tags=["users"])


@router.post("/auth/telegram", status_code=status.HTTP_204_NO_CONTENT)
async def login_telegram(
    payload: TelegramAuthSchema,
    response: Response,
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
    cookie_manager: Annotated[AuthCookieManager, Depends(get_cookie_manager)],
) -> Response:
    try:
        tokens = await service.login_telegram(payload.model_dump(exclude_none=True))
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    cookie_manager.set_user_cookies(response, tokens)
    response.headers["Cache-Control"] = "no-store"
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.post("/auth/google", status_code=status.HTTP_204_NO_CONTENT)
async def login_google(
    payload: GoogleAuthSchema,
    response: Response,
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
    cookie_manager: Annotated[AuthCookieManager, Depends(get_cookie_manager)],
) -> Response:
    try:
        tokens = await service.login_google(payload.credential)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    cookie_manager.set_user_cookies(response, tokens)
    response.headers["Cache-Control"] = "no-store"
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


def _oauth_state_error(cookie_manager: AuthCookieManager) -> Response:
    response = cookie_manager.error_response(
        status_code=400,
        detail="Invalid OAuth state",
        admin=False,
    )
    cookie_manager.clear_oauth_state_cookie(response)
    return response


@router.get("/auth/google/start", status_code=status.HTTP_302_FOUND)
async def google_auth_start(
    oauth_client: Annotated[GoogleOAuthClient, Depends(get_google_oauth_client)],
    cookie_manager: Annotated[AuthCookieManager, Depends(get_cookie_manager)],
) -> Response:
    state = secrets.token_urlsafe(32)
    try:
        url = oauth_client.authorization_url(state)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    response = RedirectResponse(url, status_code=status.HTTP_302_FOUND)
    cookie_manager.set_oauth_state_cookie(response, state)
    response.headers["Cache-Control"] = "no-store"
    return response


@router.get("/auth/google/callback", status_code=status.HTTP_302_FOUND)
async def google_auth_callback(
    code: Annotated[str, Query(min_length=1)],
    state: Annotated[str, Query(min_length=1)],
    oauth_client: Annotated[GoogleOAuthClient, Depends(get_google_oauth_client)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
    cookie_manager: Annotated[AuthCookieManager, Depends(get_cookie_manager)],
    state_cookie: Annotated[str | None, Cookie(alias=OAUTH_STATE_COOKIE)] = None,
) -> Response:
    if not state_cookie or not hmac.compare_digest(state, state_cookie):
        return _oauth_state_error(cookie_manager)
    try:
        credential = await oauth_client.exchange_code(code)
        tokens = await service.login_google(credential)
    except DomainError as exc:
        http_exc = domain_error_to_http(exc)
        response = cookie_manager.error_response(
            status_code=http_exc.status_code,
            detail=http_exc.detail,
            admin=False,
        )
        cookie_manager.clear_oauth_state_cookie(response)
        return response
    response = RedirectResponse(
        settings.COOKIE_SETTINGS.FRONTEND_AUTH_SUCCESS_URL,
        status_code=status.HTTP_302_FOUND,
    )
    cookie_manager.clear_oauth_state_cookie(response)
    cookie_manager.set_user_cookies(response, tokens)
    response.headers["Cache-Control"] = "no-store"
    return response


@router.get("/auth/telegram/start", status_code=status.HTTP_302_FOUND)
async def telegram_auth_start(
    oauth_client: Annotated[TelegramOAuthClient, Depends(get_telegram_oauth_client)],
    cookie_manager: Annotated[AuthCookieManager, Depends(get_cookie_manager)],
) -> Response:
    state = secrets.token_urlsafe(32)
    try:
        url = oauth_client.authorization_url(state)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    response = RedirectResponse(url, status_code=status.HTTP_302_FOUND)
    cookie_manager.set_oauth_state_cookie(response, state)
    response.headers["Cache-Control"] = "no-store"
    return response


@router.get("/auth/telegram/callback", status_code=status.HTTP_302_FOUND)
async def telegram_auth_callback(
    request: Request,
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
    cookie_manager: Annotated[AuthCookieManager, Depends(get_cookie_manager)],
    state_cookie: Annotated[str | None, Cookie(alias=OAUTH_STATE_COOKIE)] = None,
) -> Response:
    state = request.query_params.get("state")
    if not state or not state_cookie or not hmac.compare_digest(state, state_cookie):
        return _oauth_state_error(cookie_manager)
    payload = {
        key: value
        for key, value in request.query_params.items()
        if key != "state" and value
    }
    try:
        tokens = await service.login_telegram(payload)
    except DomainError as exc:
        http_exc = domain_error_to_http(exc)
        response = cookie_manager.error_response(
            status_code=http_exc.status_code,
            detail=http_exc.detail,
            admin=False,
        )
        cookie_manager.clear_oauth_state_cookie(response)
        return response
    response = RedirectResponse(
        settings.COOKIE_SETTINGS.FRONTEND_AUTH_SUCCESS_URL,
        status_code=status.HTTP_302_FOUND,
    )
    cookie_manager.clear_oauth_state_cookie(response)
    cookie_manager.set_user_cookies(response, tokens)
    response.headers["Cache-Control"] = "no-store"
    return response


@router.post("/auth/refresh", status_code=status.HTTP_204_NO_CONTENT)
async def refresh(
    response: Response,
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
    cookie_manager: Annotated[AuthCookieManager, Depends(get_cookie_manager)],
    refresh_token: Annotated[str | None, Cookie(alias=USER_REFRESH_COOKIE)] = None,
) -> Response:
    if not refresh_token:
        return cookie_manager.error_response(
            status_code=401,
            detail="Refresh token required",
            admin=False,
        )
    try:
        tokens = await service.refresh(refresh_token)
    except DomainError as exc:
        http_exc = domain_error_to_http(exc)
        return cookie_manager.error_response(
            status_code=http_exc.status_code,
            detail=http_exc.detail,
            admin=False,
        )
    cookie_manager.set_user_cookies(response, tokens)
    response.headers["Cache-Control"] = "no-store"
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response,
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
    cookie_manager: Annotated[AuthCookieManager, Depends(get_cookie_manager)],
    refresh_token: Annotated[str | None, Cookie(alias=USER_REFRESH_COOKIE)] = None,
) -> Response:
    try:
        if refresh_token:
            await service.logout(refresh_token)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    cookie_manager.clear_user_cookies(response)
    response.headers["Cache-Control"] = "no-store"
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
