import hmac
import secrets
from typing import Annotated
from uuid import UUID, uuid7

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
    get_current_admin,
    get_current_user,
    get_google_oauth_client,
    get_payment_service,
    get_telegram_oauth_client,
    get_transaction_service,
    get_user_service,
    get_wallet_service,
)
from adapters.api.routes.crud import domain_error_to_http
from adapters.api.schemas.auth import (
    GoogleAuthSchema,
    TelegramAuthSchema,
)
from adapters.api.schemas.payment import (
    PaymentSchema,
    StarsInvoiceCreateSchema,
    StarsInvoiceSchema,
)
from adapters.api.schemas.transaction import TransactionSchema
from adapters.api.schemas.user import (
    UserCreateSchema,
    UserProfileUpdateSchema,
    UserSchema,
    UserUpdateSchema,
)
from adapters.api.schemas.wallet import WalletSchema
from adapters.api.security import (
    OAUTH_STATE_COOKIE,
    USER_REFRESH_COOKIE,
    AuthCookieManager,
)
from adapters.oauth import GoogleOAuthClient, TelegramOAuthClient
from adapters.settings import settings
from domain.entities import Admin, Transaction, User, Wallet
from domain.enums import PaymentStatus, TransactionType
from domain.exceptions import DomainError, PaymentNotFoundError
from ports.services import (
    PaymentServiceInterface,
    TransactionServiceInterface,
    UserServiceInterface,
    WalletServiceInterface,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/auth/telegram", status_code=status.HTTP_204_NO_CONTENT)
async def login_telegram(
    payload: TelegramAuthSchema,
    response: Response,
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
    cookie_manager: Annotated[
        AuthCookieManager, Depends(get_cookie_manager)
    ],
) -> Response:
    try:
        tokens = await service.login_telegram(
            payload.model_dump(exclude_none=True)
        )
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
    cookie_manager: Annotated[
        AuthCookieManager, Depends(get_cookie_manager)
    ],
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
    oauth_client: Annotated[
        GoogleOAuthClient, Depends(get_google_oauth_client)
    ],
    cookie_manager: Annotated[
        AuthCookieManager, Depends(get_cookie_manager)
    ],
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
    oauth_client: Annotated[
        GoogleOAuthClient, Depends(get_google_oauth_client)
    ],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
    cookie_manager: Annotated[
        AuthCookieManager, Depends(get_cookie_manager)
    ],
    state_cookie: Annotated[
        str | None, Cookie(alias=OAUTH_STATE_COOKIE)
    ] = None,
) -> Response:
    if (
        not state_cookie
        or not hmac.compare_digest(state, state_cookie)
    ):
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
    oauth_client: Annotated[
        TelegramOAuthClient, Depends(get_telegram_oauth_client)
    ],
    cookie_manager: Annotated[
        AuthCookieManager, Depends(get_cookie_manager)
    ],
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
    cookie_manager: Annotated[
        AuthCookieManager, Depends(get_cookie_manager)
    ],
    state_cookie: Annotated[
        str | None, Cookie(alias=OAUTH_STATE_COOKIE)
    ] = None,
) -> Response:
    state = request.query_params.get("state")
    if (
        not state
        or not state_cookie
        or not hmac.compare_digest(state, state_cookie)
    ):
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
    cookie_manager: Annotated[
        AuthCookieManager, Depends(get_cookie_manager)
    ],
    refresh_token: Annotated[
        str | None, Cookie(alias=USER_REFRESH_COOKIE)
    ] = None,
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
    cookie_manager: Annotated[
        AuthCookieManager, Depends(get_cookie_manager)
    ],
    refresh_token: Annotated[
        str | None, Cookie(alias=USER_REFRESH_COOKIE)
    ] = None,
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


@router.get("/me", response_model=UserSchema)
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    return current_user


@router.get("/me/wallet", response_model=WalletSchema)
async def get_my_wallet(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[WalletServiceInterface, Depends(get_wallet_service)],
) -> Wallet:
    try:
        return await service.get_for_user(current_user.id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/me/transactions", response_model=list[TransactionSchema])
async def list_my_transactions(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        TransactionServiceInterface, Depends(get_transaction_service)
    ],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    transaction_type: TransactionType | None = Query(
        default=None, alias="type"
    ),
) -> list[Transaction]:
    try:
        return await service.list_for_user(
            current_user.id,
            skip=skip,
            limit=limit,
            type=transaction_type,
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/me/transactions/count", response_model=int)
async def count_my_transactions(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        TransactionServiceInterface, Depends(get_transaction_service)
    ],
    transaction_type: TransactionType | None = Query(
        default=None, alias="type"
    ),
) -> int:
    try:
        return await service.count_for_user(
            current_user.id, type=transaction_type
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.patch("/me", response_model=UserSchema)
async def update_me(
    payload: UserProfileUpdateSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.update_profile(
            current_user.id, **payload.model_dump(exclude_unset=True)
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.post("/me/link/telegram", response_model=UserSchema)
async def link_telegram(
    payload: TelegramAuthSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.link_telegram(
            current_user.id, payload.model_dump(exclude_none=True)
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.delete("/me/link/telegram", response_model=UserSchema)
async def unlink_telegram(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.unlink_telegram(current_user.id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.post("/me/link/google", response_model=UserSchema)
async def link_google(
    payload: GoogleAuthSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.link_google(current_user.id, payload.credential)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.delete("/me/link/google", response_model=UserSchema)
async def unlink_google(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.unlink_google(current_user.id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.post(
    "/me/payments/stars",
    response_model=StarsInvoiceSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_stars_invoice(
    payload: StarsInvoiceCreateSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        PaymentServiceInterface, Depends(get_payment_service)
    ],
) -> StarsInvoiceSchema:
    try:
        invoice = await service.create_stars_invoice(
            current_user,
            payload.credits,
            title="Donaraid credits",
            description=f"{payload.credits} credit(s) for Donaraid",
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return StarsInvoiceSchema(
        payment_id=invoice.payment_id,
        invoice_link=invoice.invoice_link,
        stars=invoice.stars,
        credits=invoice.credits,
    )


@router.get("/me/payments", response_model=list[PaymentSchema])
async def list_my_payments(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        PaymentServiceInterface, Depends(get_payment_service)
    ],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    payment_status: PaymentStatus | None = Query(default=None, alias="status"),
) -> list:
    try:
        return await service.list_user_payments(
            current_user.id,
            skip=skip,
            limit=limit,
            status=payment_status,
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/me/payments/{payment_id}", response_model=PaymentSchema)
async def get_my_payment(
    payment_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        PaymentServiceInterface, Depends(get_payment_service)
    ],
):
    try:
        payment = await service.get_user_payment(
            current_user.id, payment_id
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    if payment is None:
        raise domain_error_to_http(PaymentNotFoundError())
    return payment


@router.post(
    "/me/payments/{payment_id}/cancel",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def cancel_my_payment(
    payment_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        PaymentServiceInterface, Depends(get_payment_service)
    ],
) -> Response:
    try:
        await service.cancel_pending(current_user.id, payment_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "",
    response_model=UserSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_user(
    payload: UserCreateSchema,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.create(User(id=uuid7(), **payload.model_dump()))
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("", response_model=list[UserSchema])
async def list_users(
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[User]:
    try:
        return await service.list(skip=skip, limit=limit)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/count", response_model=int)
async def count_users(
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> int:
    try:
        return await service.count()
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/{record_id}", response_model=UserSchema)
async def get_user(
    record_id: UUID,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.get(record_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.patch("/{record_id}", response_model=UserSchema)
async def update_user(
    record_id: UUID,
    payload: UserUpdateSchema,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.update(
            record_id, **payload.model_dump(exclude_unset=True)
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.delete(
    "/{record_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_user(
    record_id: UUID,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> Response:
    try:
        await service.delete(record_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{record_id}/block", response_model=UserSchema)
async def block_user(
    record_id: UUID,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.set_blocked(record_id, True)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.post("/{record_id}/unblock", response_model=UserSchema)
async def unblock_user(
    record_id: UUID,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.set_blocked(record_id, False)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
