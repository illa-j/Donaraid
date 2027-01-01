from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from dataclasses import dataclass

from adapters.database import DatabaseManager, session_scope
from adapters.database.repositories import (
    PaymentRepository,
    UserRefreshTokenRepository,
    UserRepository,
    WalletRepository,
)
from adapters.oauth import GoogleIdTokenVerifier, TelegramAuthVerifier
from adapters.payments import (
    close_telegram_stars_payments,
    get_telegram_stars_payments,
)
from adapters.settings import settings
from adapters.tokens import JwtProvider
from domain.services import PaymentService, UserService, WalletService
from ports.services import (
    GoogleAuthVerifierInterface,
    PaymentProviderInterface,
    PaymentServiceInterface,
    TelegramAuthVerifierInterface,
    UserServiceInterface,
    WalletServiceInterface,
)
from ports.tokens import JwtProviderInterface


@dataclass(frozen=True)
class BotServices:
    user_service: UserServiceInterface
    payment_service: PaymentServiceInterface
    wallet_service: WalletServiceInterface


ServicesScope = Callable[[], AbstractAsyncContextManager[BotServices]]


def _refresh_token_days() -> int:
    minutes = settings.JWT_TOKEN_SETTINGS.REFRESH_KEY_TIMEDELTA_MINUTES
    return max(minutes // (24 * 60), 1)


def _token_ttl_seconds() -> tuple[int, int]:
    jwt = settings.JWT_TOKEN_SETTINGS
    return (
        jwt.ACCESS_KEY_TIMEDELTA_MINUTES * 60,
        jwt.REFRESH_KEY_TIMEDELTA_MINUTES * 60,
    )


def _build_user_service(
    db: DatabaseManager,
    jwt_provider: JwtProviderInterface,
    telegram_verifier: TelegramAuthVerifierInterface,
    google_verifier: GoogleAuthVerifierInterface,
) -> UserServiceInterface:
    access_ttl, refresh_ttl = _token_ttl_seconds()
    return UserService(
        UserRepository(db),
        WalletRepository(db),
        UserRefreshTokenRepository(db),
        jwt_provider,
        telegram_verifier,
        google_verifier,
        db,
        refresh_token_days=_refresh_token_days(),
        access_expires_in=access_ttl,
        refresh_expires_in=refresh_ttl,
    )


def _build_payment_service(
    db: DatabaseManager,
    provider: PaymentProviderInterface,
) -> PaymentServiceInterface:
    stars = settings.STARS_SETTINGS
    return PaymentService(
        PaymentRepository(db),
        UserRepository(db),
        WalletRepository(db),
        provider,
        db,
        stars_per_credit=stars.STARS_PER_CREDIT,
        min_credits=stars.MIN_CREDITS,
        max_credits=stars.MAX_CREDITS,
    )


def _build_wallet_service(db: DatabaseManager) -> WalletServiceInterface:
    return WalletService(WalletRepository(db), db)


class BotContainer:
    def __init__(
        self,
        *,
        provider: PaymentProviderInterface | None = None,
        jwt_provider: JwtProviderInterface | None = None,
        telegram_verifier: TelegramAuthVerifierInterface | None = None,
        google_verifier: GoogleAuthVerifierInterface | None = None,
    ) -> None:
        self._owns_provider = provider is None
        self._provider = provider or get_telegram_stars_payments()
        self._jwt_provider = jwt_provider or JwtProvider()
        self._telegram_verifier = telegram_verifier or TelegramAuthVerifier()
        self._google_verifier = google_verifier or GoogleIdTokenVerifier()

    def services_for(self, db: DatabaseManager) -> BotServices:
        return BotServices(
            user_service=_build_user_service(
                db,
                self._jwt_provider,
                self._telegram_verifier,
                self._google_verifier,
            ),
            payment_service=_build_payment_service(db, self._provider),
            wallet_service=_build_wallet_service(db),
        )

    @asynccontextmanager
    async def services_scope(self) -> AsyncIterator[BotServices]:
        async with session_scope() as session:
            yield self.services_for(DatabaseManager(session))

    async def close(self) -> None:
        if self._owns_provider:
            await close_telegram_stars_payments()
        else:
            await self._provider.close()
