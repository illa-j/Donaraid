from adapters.database import DatabaseManager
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
    OverlayActionRepository,
    OverlayRepository,
    PaymentRepository,
    TransactionRepository,
    UserRefreshTokenRepository,
    UserRepository,
    WalletRepository,
)
from adapters.settings import settings
from domain.security import ResultUploadTokenSigner
from domain.services import (
    AdminService,
    AnimationService,
    CharacterService,
    CollectionService,
    GenerationService,
    LiveChannelService,
    LiveEventService,
    LiveTriggerService,
    MaintenanceService,
    OverlayActionService,
    OverlayService,
    PaymentService,
    TransactionService,
    UserService,
    WalletService,
)
from domain.services.generation_pipeline import GenerationPipelineService
from domain.services.generation_scheduling import GenerationSchedulingService
from ports.security import PasswordHasherInterface
from ports.services import (
    AdminServiceInterface,
    AnimationServiceInterface,
    CharacterServiceInterface,
    CollectionServiceInterface,
    GenerationDispatchQueueInterface,
    GenerationInputBufferInterface,
    GenerationProviderInterface,
    GenerationResultSignerInterface,
    GenerationServiceInterface,
    GoogleAuthVerifierInterface,
    LiveChannelServiceInterface,
    LiveEventServiceInterface,
    LiveTriggerServiceInterface,
    MaintenanceServiceInterface,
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


def refresh_token_days() -> int:
    minutes = settings.JWT_TOKEN_SETTINGS.REFRESH_KEY_TIMEDELTA_MINUTES
    return max(minutes // (24 * 60), 1)


def token_ttl_seconds() -> tuple[int, int]:
    jwt = settings.JWT_TOKEN_SETTINGS
    return (
        jwt.ACCESS_KEY_TIMEDELTA_MINUTES * 60,
        jwt.REFRESH_KEY_TIMEDELTA_MINUTES * 60,
    )


def build_admin_service(
    db: DatabaseManager,
    jwt_provider: JwtProviderInterface,
    password_hasher: PasswordHasherInterface,
) -> AdminServiceInterface:
    access_ttl, refresh_ttl = token_ttl_seconds()
    return AdminService(
        AdminRepository(db),
        AdminRefreshTokenRepository(db),
        jwt_provider,
        password_hasher,
        db,
        refresh_token_days=refresh_token_days(),
        access_expires_in=access_ttl,
        refresh_expires_in=refresh_ttl,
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


def build_character_service(db: DatabaseManager) -> CharacterServiceInterface:
    return CharacterService(CharacterRepository(db), db)


def build_animation_service(db: DatabaseManager) -> AnimationServiceInterface:
    return AnimationService(AnimationRepository(db), CharacterRepository(db), db)


def build_collection_service(db: DatabaseManager) -> CollectionServiceInterface:
    return CollectionService(CollectionRepository(db), CharacterRepository(db), db)


def build_generation_service(db: DatabaseManager) -> GenerationServiceInterface:
    return GenerationService(
        GenerationRepository(db),
        CharacterRepository(db),
        AnimationRepository(db),
        db,
    )


def build_generation_pipeline_service(
    db: DatabaseManager,
    generation_provider: GenerationProviderInterface,
    *,
    input_buffer: GenerationInputBufferInterface | None = None,
    storage: ObjectStorageInterface | None = None,
    result_signer: GenerationResultSignerInterface | None = None,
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


def build_transaction_service(db: DatabaseManager) -> TransactionServiceInterface:
    return TransactionService(TransactionRepository(db), db)


def build_live_channel_service(db: DatabaseManager) -> LiveChannelServiceInterface:
    return LiveChannelService(LiveChannelRepository(db), db)


def build_overlay_service(db: DatabaseManager) -> OverlayServiceInterface:
    return OverlayService(
        OverlayRepository(db),
        CharacterRepository(db),
        AnimationRepository(db),
        LiveChannelRepository(db),
        db,
    )


def build_overlay_action_service(db: DatabaseManager) -> OverlayActionServiceInterface:
    return OverlayActionService(OverlayActionRepository(db), db)


def build_live_trigger_service(db: DatabaseManager) -> LiveTriggerServiceInterface:
    return LiveTriggerService(
        LiveTriggerRepository(db),
        CharacterRepository(db),
        AnimationRepository(db),
        db,
    )


def build_live_event_service(
    db: DatabaseManager,
    notifier: OverlayActionNotifierInterface,
) -> LiveEventServiceInterface:
    return LiveEventService(
        LiveEventRepository(db),
        OverlayRepository(db),
        LiveChannelRepository(db),
        LiveTriggerRepository(db),
        OverlayActionRepository(db),
        db,
        notifier,
    )


def build_maintenance_service(db: DatabaseManager) -> MaintenanceServiceInterface:
    return MaintenanceService(
        UserRefreshTokenRepository(db),
        AdminRefreshTokenRepository(db),
        OverlayActionRepository(db),
        LiveEventRepository(db),
        db,
    )


def build_result_upload_signer() -> ResultUploadTokenSigner:
    generation = settings.GENERATION_SETTINGS
    secret = (
        generation.GENERATION_RESULT_TOKEN_SECRET
        or settings.JWT_TOKEN_SETTINGS.SECRET_KEY_ACCESS
    )
    return ResultUploadTokenSigner(
        secret=secret,
        ttl_seconds=generation.GENERATION_RESULT_TOKEN_TTL_SECONDS,
    )


def build_generation_scheduling_service(
    queue: GenerationDispatchQueueInterface,
) -> GenerationSchedulingService:
    return GenerationSchedulingService(queue)
