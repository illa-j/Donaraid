from adapters.database import DatabaseManager
from adapters.database.repositories import (
    PaymentRepository,
    UserRefreshTokenRepository,
    UserRepository,
    WalletRepository,
)
from adapters.settings import settings
from domain.services import (
    PaymentService,
    UserService,
    WalletService,
)
from ports.services import (
    GoogleAuthVerifierInterface,
    PaymentProviderInterface,
    PaymentServiceInterface,
    TelegramAuthVerifierInterface,
    UserServiceInterface,
    WalletServiceInterface,
)
from ports.tokens import JwtProviderInterface


def refresh_token_days() -> int:
    minutes = settings.JWT_TOKEN_SETTINGS.REFRESH_KEY_TIMEDELTA_MINUTES
    return max(minutes // (24 * 60), 1)


def token_ttl_seconds() -> tuple[int, int]:
    jwt = settings.JWT_TOKEN_SETTINGS
    return (
        jwt.ACCESS_KEY_TIMEDELTA_MINUTES * 60,
        jwt.REFRESH_KEY_TIMEDELTA_MINUTES * 60,
    )


def build_user_service(
    db: DatabaseManager,
    jwt_provider: JwtProviderInterface,
    telegram_verifier: TelegramAuthVerifierInterface,
    google_verifier: GoogleAuthVerifierInterface,
) -> UserServiceInterface:
    access_ttl, refresh_ttl = token_ttl_seconds()
    return UserService(
        UserRepository(db),
        WalletRepository(db),
        UserRefreshTokenRepository(db),
        jwt_provider,
        telegram_verifier,
        google_verifier,
        db,
        refresh_token_days=refresh_token_days(),
        access_expires_in=access_ttl,
        refresh_expires_in=refresh_ttl,
    )


def build_wallet_service(db: DatabaseManager) -> WalletServiceInterface:
    return WalletService(WalletRepository(db), db)


def build_payment_service(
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
