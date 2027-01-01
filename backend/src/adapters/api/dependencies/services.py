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
from adapters.api.dependencies.live import get_overlay_notifier
from adapters.api.dependencies.providers import get_generation_provider
from adapters.api.dependencies.storage import get_object_storage
from adapters.container import (
    build_admin_service,
    build_animation_service,
    build_character_service,
    build_collection_service,
    build_generation_pipeline_service,
    build_generation_service,
    build_live_channel_service,
    build_live_event_service,
    build_live_trigger_service,
    build_overlay_action_service,
    build_overlay_service,
    build_payment_service,
    build_transaction_service,
    build_user_service,
    build_wallet_service,
)
from domain.services.generation_pipeline import GenerationPipelineService
from ports.security import PasswordHasherInterface
from ports.services import (
    AdminServiceInterface,
    AnimationServiceInterface,
    CharacterServiceInterface,
    CollectionServiceInterface,
    GenerationInputBufferInterface,
    GenerationProviderInterface,
    GenerationResultSignerInterface,
    GenerationServiceInterface,
    GoogleAuthVerifierInterface,
    LiveChannelServiceInterface,
    LiveEventServiceInterface,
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


def get_admin_service(
    db: DbDep,
    jwt_provider: Annotated[JwtProviderInterface, Depends(get_jwt_provider)],
    password_hasher: Annotated[PasswordHasherInterface, Depends(get_password_hasher)],
) -> AdminServiceInterface:
    return build_admin_service(db, jwt_provider, password_hasher)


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
    return build_user_service(db, jwt_provider, telegram_verifier, google_verifier)


def get_character_service(db: DbDep) -> CharacterServiceInterface:
    return build_character_service(db)


def get_animation_service(db: DbDep) -> AnimationServiceInterface:
    return build_animation_service(db)


def get_collection_service(db: DbDep) -> CollectionServiceInterface:
    return build_collection_service(db)


def get_generation_service(db: DbDep) -> GenerationServiceInterface:
    return build_generation_service(db)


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
    return build_generation_pipeline_service(
        db,
        generation_provider,
        input_buffer=input_buffer,
        storage=storage,
        result_signer=result_signer,
    )


def get_wallet_service(db: DbDep) -> WalletServiceInterface:
    return build_wallet_service(db)


def get_payment_service(
    db: DbDep,
    provider: Annotated[PaymentProviderInterface, Depends(get_payment_provider)],
) -> PaymentServiceInterface:
    return build_payment_service(db, provider)


def get_transaction_service(db: DbDep) -> TransactionServiceInterface:
    return build_transaction_service(db)


def get_live_channel_service(db: DbDep) -> LiveChannelServiceInterface:
    return build_live_channel_service(db)


def get_overlay_service(db: DbDep) -> OverlayServiceInterface:
    return build_overlay_service(db)


def get_overlay_action_service(db: DbDep) -> OverlayActionServiceInterface:
    return build_overlay_action_service(db)


def get_live_trigger_service(db: DbDep) -> LiveTriggerServiceInterface:
    return build_live_trigger_service(db)


def get_live_event_service(
    db: DbDep,
    notifier: Annotated[OverlayActionNotifierInterface, Depends(get_overlay_notifier)],
) -> LiveEventServiceInterface:
    return build_live_event_service(db, notifier)
