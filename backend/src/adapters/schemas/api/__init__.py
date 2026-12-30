# ruff: noqa: I001
from adapters.schemas.common.base import ApiSchema, PartialUpdateSchema
from adapters.schemas.api.animation import (
    AnimationCreateSchema,
    AnimationSchema,
    AnimationUpdateSchema,
    UserAnimationCreateSchema,
    UserAnimationUpdateSchema,
)
from adapters.schemas.api.character import (
    CharacterCreateSchema,
    CharacterSchema,
    CharacterUpdateSchema,
    UserCharacterCreateSchema,
    UserCharacterUpdateSchema,
)
from adapters.schemas.api.collection import (
    CollectionCreateSchema,
    CollectionSchema,
    CollectionUpdateSchema,
    PublicCollectionSchema,
    UserCollectionCreateSchema,
    UserCollectionUpdateSchema,
)
from adapters.schemas.api.overlay import (
    OverlayCreateSchema,
    OverlaySchema,
    OverlayUpdateSchema,
    PublicOverlaySchema,
    UserOverlayCreateSchema,
    UserOverlayUpdateSchema,
)
from adapters.schemas.api.admin import (
    AdminCreateSchema,
    AdminSchema,
    AdminUpdateSchema,
)
from adapters.schemas.api.auth import (
    AdminLoginSchema,
    ChangePasswordSchema,
    GoogleAuthSchema,
    TelegramAuthSchema,
)
from adapters.schemas.api.generation import (
    AnimationGenerationCreateSchema,
    CharacterGenerationCreateSchema,
    GenerationCreateSchema,
    GenerationDurationLimitsSchema,
    GenerationOptionsSchema,
    GenerationProviderOptionSchema,
    GenerationSchema,
    GenerationUpdateSchema,
)
from adapters.schemas.api.live_channel import (
    LiveChannelCreateSchema,
    LiveChannelSchema,
    LiveChannelUpdateSchema,
    UserLiveChannelCreateSchema,
    UserLiveChannelUpdateSchema,
)
from adapters.schemas.api.live_event import (
    LiveEventIngestResponseSchema,
    LiveEventIngestSchema,
    LiveEventSchema,
)
from adapters.schemas.api.live_trigger import (
    LiveTriggerCreateSchema,
    LiveTriggerSchema,
    LiveTriggerUpdateSchema,
    UserLiveTriggerCreateSchema,
    UserLiveTriggerUpdateSchema,
)
from adapters.schemas.api.payment import (
    PaymentSchema,
    StarsInvoiceCreateSchema,
    StarsInvoiceSchema,
)
from adapters.schemas.api.transaction import TransactionSchema
from adapters.schemas.api.upload import (
    UploadPresignRequestSchema,
    UploadPresignResponseSchema,
)
from adapters.schemas.api.webhook import RunPodWebhookSchema
from adapters.schemas.api.user import (
    UserCreateSchema,
    UserProfileUpdateSchema,
    UserSchema,
    UserUpdateSchema,
)
from adapters.schemas.api.wallet import (
    WalletAdjustmentSchema,
    WalletSchema,
)

__all__ = [
    "AdminCreateSchema",
    "AdminLoginSchema",
    "AdminSchema",
    "AdminUpdateSchema",
    "AnimationCreateSchema",
    "AnimationGenerationCreateSchema",
    "AnimationSchema",
    "AnimationUpdateSchema",
    "ApiSchema",
    "ChangePasswordSchema",
    "CharacterCreateSchema",
    "CharacterGenerationCreateSchema",
    "CharacterSchema",
    "CharacterUpdateSchema",
    "CollectionCreateSchema",
    "CollectionSchema",
    "CollectionUpdateSchema",
    "GenerationCreateSchema",
    "GenerationDurationLimitsSchema",
    "GenerationOptionsSchema",
    "GenerationProviderOptionSchema",
    "GenerationSchema",
    "GenerationUpdateSchema",
    "GoogleAuthSchema",
    "LiveChannelCreateSchema",
    "LiveChannelSchema",
    "LiveChannelUpdateSchema",
    "LiveEventIngestResponseSchema",
    "LiveEventIngestSchema",
    "LiveEventSchema",
    "LiveTriggerCreateSchema",
    "LiveTriggerSchema",
    "LiveTriggerUpdateSchema",
    "OverlayCreateSchema",
    "OverlaySchema",
    "OverlayUpdateSchema",
    "PartialUpdateSchema",
    "PaymentSchema",
    "PublicCollectionSchema",
    "PublicOverlaySchema",
    "RunPodWebhookSchema",
    "StarsInvoiceCreateSchema",
    "StarsInvoiceSchema",
    "TelegramAuthSchema",
    "TransactionSchema",
    "UploadPresignRequestSchema",
    "UploadPresignResponseSchema",
    "UserAnimationCreateSchema",
    "UserAnimationUpdateSchema",
    "UserCharacterCreateSchema",
    "UserCharacterUpdateSchema",
    "UserCollectionCreateSchema",
    "UserCollectionUpdateSchema",
    "UserCreateSchema",
    "UserLiveChannelCreateSchema",
    "UserLiveChannelUpdateSchema",
    "UserLiveTriggerCreateSchema",
    "UserLiveTriggerUpdateSchema",
    "UserOverlayCreateSchema",
    "UserOverlayUpdateSchema",
    "UserProfileUpdateSchema",
    "UserSchema",
    "UserUpdateSchema",
    "WalletAdjustmentSchema",
    "WalletSchema",
]
