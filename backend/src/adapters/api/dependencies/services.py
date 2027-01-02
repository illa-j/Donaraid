from typing import Annotated

from fastapi import Depends

from adapters.api.dependencies import (
    DbDep,
    get_google_verifier,
    get_jwt_provider,
    get_password_hasher,
    get_payment_provider,
    get_telegram_verifier,
)
from adapters.api.dependencies.generation import (
    get_generation_input_buffer,
    get_generation_result_signer,
)
from adapters.api.dependencies.live import (
    get_extension_pairing_store,
    get_overlay_notifier,
)
from adapters.api.dependencies.providers import get_generation_provider
from adapters.api.dependencies.storage import get_object_storage
from adapters.database.repositories import (
    AdminRefreshTokenRepository,
    AdminRepository,
    AnimationRepository,
    CharacterRepository,
    CollectionRepository,
    GenerationRepository,
    LiveChannelRepository,
    LiveEventRepository,
    LiveExtensionConnectionRepository,
    LiveTriggerRepository,
    OverlayActionRepository,
    OverlayRepository,
    PaymentRepository,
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
    LiveExtensionService,
    LiveTriggerService,
    OverlayActionService,
    OverlayService,
    PaymentService,
    TransactionService,
    UserService,
    WalletService,
)
from domain.services.generation_pipeline import GenerationPipelineService
from ports.security import PasswordHasherInterface
from ports.services import (
    AdminServiceInterface,
    AnimationServiceInterface,
    CharacterServiceInterface,
    CollectionServiceInterface,
    ExtensionPairingStoreInterface,
    GenerationInputBufferInterface,
    GenerationProviderInterface,
    GenerationResultSignerInterface,
    GenerationServiceInterface,
    GoogleAuthVerifierInterface,
    LiveChannelServiceInterface,
    LiveEventServiceInterface,
    LiveExtensionServiceInterface,
    LiveTriggerServiceInterface,
    ObjectStorageInterface,
    OverlayActionNotifierInterface,
    OverlayActionServiceInterface,
    OverlayServiceInterface,
    PaymentProviderInterface,
    PaymentServiceInterface,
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
    jwt_provider: Annotated[JwtProviderInterface, Depends(get_jwt_provider)],
    password_hasher: Annotated[PasswordHasherInterface, Depends(get_password_hasher)],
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
    jwt_provider: Annotated[JwtProviderInterface, Depends(get_jwt_provider)],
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
    return AnimationService(AnimationRepository(db), CharacterRepository(db), db)


def get_collection_service(db: DbDep) -> CollectionServiceInterface:
    return CollectionService(CollectionRepository(db), CharacterRepository(db), db)


def get_generation_service(db: DbDep) -> GenerationServiceInterface:
    return GenerationService(
        GenerationRepository(db),
        CharacterRepository(db),
        AnimationRepository(db),
        db,
    )


def get_generation_pipeline_service(
    db: DbDep,
    generation_provider: Annotated[
        GenerationProviderInterface, Depends(get_generation_provider)
    ],
    input_buffer: Annotated[
        GenerationInputBufferInterface, Depends(get_generation_input_buffer)
    ],
    storage: Annotated[ObjectStorageInterface, Depends(get_object_storage)],
    result_signer: Annotated[
        GenerationResultSignerInterface, Depends(get_generation_result_signer)
    ],
) -> GenerationPipelineService:
    generation_settings = settings.GENERATION_SETTINGS
    return GenerationPipelineService(
        GenerationRepository(db),
        CharacterRepository(db),
        AnimationRepository(db),
        WalletRepository(db),
        generation_provider,
        db,
        policy=generation_settings.policy(),
        input_buffer=input_buffer,
        storage=storage,
        result_signer=result_signer,
        runtime_policy=generation_settings.runtime_policy(),
    )


def get_wallet_service(db: DbDep) -> WalletServiceInterface:
    return WalletService(WalletRepository(db), db)


def get_payment_service(
    db: DbDep,
    provider: Annotated[PaymentProviderInterface, Depends(get_payment_provider)],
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
        LiveChannelRepository(db),
        db,
    )


def get_overlay_action_service(db: DbDep) -> OverlayActionServiceInterface:
    return OverlayActionService(OverlayActionRepository(db), db)


def get_live_trigger_service(db: DbDep) -> LiveTriggerServiceInterface:
    return LiveTriggerService(
        LiveTriggerRepository(db),
        CharacterRepository(db),
        AnimationRepository(db),
        db,
    )


def get_live_event_service(
    db: DbDep,
    notifier: Annotated[OverlayActionNotifierInterface, Depends(get_overlay_notifier)],
) -> LiveEventServiceInterface:
    return LiveEventService(
        LiveEventRepository(db),
        OverlayRepository(db),
        LiveChannelRepository(db),
        LiveTriggerRepository(db),
        OverlayActionRepository(db),
        db,
        notifier,
        live_extension_connection_repository=LiveExtensionConnectionRepository(db),
    )


def get_live_extension_service(
    db: DbDep,
    pairing_store: Annotated[
        ExtensionPairingStoreInterface, Depends(get_extension_pairing_store)
    ],
) -> LiveExtensionServiceInterface:
    return LiveExtensionService(
        LiveExtensionConnectionRepository(db),
        OverlayRepository(db),
        pairing_store,
        db,
    )
