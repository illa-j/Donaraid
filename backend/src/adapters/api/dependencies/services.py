from typing import Annotated

from fastapi import Depends

from adapters.api.dependencies.database import DbDep
from adapters.api.dependencies.security import (
    get_google_verifier,
    get_jwt_provider,
    get_password_hasher,
    get_payment_provider,
    get_telegram_verifier,
)
from adapters.database.repositories import (
    AdminRefreshTokenRepository,
    AdminRepository,
    AnimationRepository,
    CharacterRepository,
    CollectionRepository,
    GenerationRepository,
    LiveChannelRepository,
    LiveEventRepository,
    LiveTriggerRepository,
    OverlayRepository,
    PaymentRepository,
    StreamSessionRepository,
    TransactionRepository,
    UserRefreshTokenRepository,
    UserRepository,
    WalletRepository,
)
from adapters.settings import settings
from domain.services import (
    AdminService,
    AnimationService,
    CharacterService,
    CollectionService,
    GenerationService,
    LiveChannelService,
    LiveEventService,
    LiveTriggerService,
    OverlayService,
    PaymentService,
    StreamSessionService,
    TransactionService,
    UserService,
    WalletService,
)
from ports.security import PasswordHasherInterface
from ports.services import (
    AdminServiceInterface,
    AnimationServiceInterface,
    CharacterServiceInterface,
    CollectionServiceInterface,
    GenerationServiceInterface,
    GoogleAuthVerifierInterface,
    LiveChannelServiceInterface,
    LiveEventServiceInterface,
    LiveTriggerServiceInterface,
    OverlayServiceInterface,
    PaymentProviderInterface,
    PaymentServiceInterface,
    StreamSessionServiceInterface,
    TelegramAuthVerifierInterface,
    TransactionServiceInterface,
    UserServiceInterface,
    WalletServiceInterface,
)
from ports.tokens import JwtProviderInterface


def _refresh_token_days() -> int:
    minutes = settings.JWT_TOKEN_SETTINGS.REFRESH_KEY_TIMEDELTA_MINUTES
    return max(minutes // (24 * 60), 1)


def _token_ttl_seconds() -> tuple[int, int]:
    jwt = settings.JWT_TOKEN_SETTINGS
    return (
        jwt.ACCESS_KEY_TIMEDELTA_MINUTES * 60,
        jwt.REFRESH_KEY_TIMEDELTA_MINUTES * 60,
    )


def get_admin_service(
    db: DbDep,
    jwt_provider: Annotated[
        JwtProviderInterface, Depends(get_jwt_provider)
    ],
    password_hasher: Annotated[
        PasswordHasherInterface, Depends(get_password_hasher)
    ],
) -> AdminServiceInterface:
    access_ttl, refresh_ttl = _token_ttl_seconds()
    return AdminService(
        AdminRepository(db),
        AdminRefreshTokenRepository(db),
        jwt_provider,
        password_hasher,
        db,
        refresh_token_days=_refresh_token_days(),
        access_expires_in=access_ttl,
        refresh_expires_in=refresh_ttl,
    )


def get_user_service(
    db: DbDep,
    jwt_provider: Annotated[
        JwtProviderInterface, Depends(get_jwt_provider)
    ],
    telegram_verifier: Annotated[
        TelegramAuthVerifierInterface, Depends(get_telegram_verifier)
    ],
    google_verifier: Annotated[
        GoogleAuthVerifierInterface, Depends(get_google_verifier)
    ],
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


def get_character_service(db: DbDep) -> CharacterServiceInterface:
    return CharacterService(CharacterRepository(db), db)


def get_animation_service(db: DbDep) -> AnimationServiceInterface:
    return AnimationService(
        AnimationRepository(db), CharacterRepository(db), db
    )


def get_collection_service(db: DbDep) -> CollectionServiceInterface:
    return CollectionService(
        CollectionRepository(db), CharacterRepository(db), db
    )


def get_generation_service(db: DbDep) -> GenerationServiceInterface:
    return GenerationService(
        GenerationRepository(db),
        CharacterRepository(db),
        AnimationRepository(db),
        db,
    )


def get_wallet_service(db: DbDep) -> WalletServiceInterface:
    return WalletService(WalletRepository(db), db)


def get_payment_service(
    db: DbDep,
    provider: Annotated[
        PaymentProviderInterface, Depends(get_payment_provider)
    ],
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


def get_transaction_service(db: DbDep) -> TransactionServiceInterface:
    return TransactionService(TransactionRepository(db), db)


def get_live_channel_service(db: DbDep) -> LiveChannelServiceInterface:
    return LiveChannelService(LiveChannelRepository(db), db)


def get_overlay_service(db: DbDep) -> OverlayServiceInterface:
    return OverlayService(
        OverlayRepository(db),
        CharacterRepository(db),
        AnimationRepository(db),
        db,
    )


def get_stream_session_service(db: DbDep) -> StreamSessionServiceInterface:
    return StreamSessionService(
        StreamSessionRepository(db),
        LiveChannelRepository(db),
        OverlayRepository(db),
        CharacterRepository(db),
        db,
    )


def get_live_trigger_service(db: DbDep) -> LiveTriggerServiceInterface:
    return LiveTriggerService(
        LiveTriggerRepository(db),
        CharacterRepository(db),
        AnimationRepository(db),
        db,
    )


def get_live_event_service(db: DbDep) -> LiveEventServiceInterface:
    return LiveEventService(LiveEventRepository(db), db)
