# ruff: noqa: I001
from adapters.api.schemas.common.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.api.animation import (
    AnimationCreateSchema,
    AnimationSchema,
    AnimationUpdateSchema,
    UserAnimationCreateSchema,
    UserAnimationUpdateSchema,
)
from adapters.api.schemas.api.character import (
    CharacterCreateSchema,
    CharacterSchema,
    CharacterUpdateSchema,
    UserCharacterCreateSchema,
    UserCharacterUpdateSchema,
)
from adapters.api.schemas.api.collection import (
    CollectionCreateSchema,
    CollectionSchema,
    CollectionUpdateSchema,
    PublicCollectionSchema,
    UserCollectionCreateSchema,
    UserCollectionUpdateSchema,
)
from adapters.api.schemas.api.overlay import (
    OverlayCreateSchema,
    OverlaySchema,
    OverlayUpdateSchema,
    PublicOverlaySchema,
    UserOverlayCreateSchema,
    UserOverlayUpdateSchema,
)
from adapters.api.schemas.api.admin import (
    AdminCreateSchema,
    AdminSchema,
    AdminUpdateSchema,
)
from adapters.api.schemas.api.auth import (
    AdminLoginSchema,
    ChangePasswordSchema,
    GoogleAuthSchema,
    TelegramAuthSchema,
)
from adapters.api.schemas.api.generation import (
    AnimationGenerationCreateSchema,
    GenerationCreateSchema,
    GenerationDurationLimitsSchema,
    GenerationOptionsSchema,
    GenerationProviderOptionSchema,
    GenerationResultMetaSchema,
    GenerationResultUploadResponseSchema,
    GenerationSchema,
    GenerationUpdateSchema,
)
from adapters.api.schemas.api.live_channel import (
    LiveChannelCreateSchema,
    LiveChannelSchema,
    LiveChannelUpdateSchema,
    UserLiveChannelCreateSchema,
    UserLiveChannelUpdateSchema,
)
from adapters.api.schemas.api.live_event import (
    LiveEventIngestResponseSchema,
    LiveEventIngestSchema,
    LiveEventSchema,
)
from adapters.api.schemas.api.live_extension import (
    LiveExtensionCatalogItemSchema,
    LiveExtensionConnectionSchema,
    LiveExtensionPairRequestSchema,
    LiveExtensionPairSchema,
    LiveExtensionPairingCodeCreateSchema,
    LiveExtensionPairingCodeSchema,
)
from adapters.api.schemas.api.live_trigger import (
    LiveTriggerCreateSchema,
    LiveTriggerSchema,
    LiveTriggerUpdateSchema,
    UserLiveTriggerCreateSchema,
    UserLiveTriggerUpdateSchema,
)
from adapters.api.schemas.api.payment import (
    PaymentSchema,
    StarsInvoiceCreateSchema,
    StarsInvoiceSchema,
)
from adapters.api.schemas.api.transaction import TransactionSchema
from adapters.api.schemas.api.user import (
    UserCreateSchema,
    UserProfileUpdateSchema,
    UserSchema,
    UserUpdateSchema,
)
from adapters.api.schemas.api.wallet import (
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
    "CharacterSchema",
    "CharacterUpdateSchema",
    "CollectionCreateSchema",
    "CollectionSchema",
    "CollectionUpdateSchema",
    "GenerationCreateSchema",
    "GenerationDurationLimitsSchema",
    "GenerationOptionsSchema",
    "GenerationProviderOptionSchema",
    "GenerationResultMetaSchema",
    "GenerationResultUploadResponseSchema",
    "GenerationSchema",
    "GenerationUpdateSchema",
    "GoogleAuthSchema",
    "LiveChannelCreateSchema",
    "LiveChannelSchema",
    "LiveChannelUpdateSchema",
    "LiveEventIngestResponseSchema",
    "LiveEventIngestSchema",
    "LiveEventSchema",
    "LiveExtensionCatalogItemSchema",
    "LiveExtensionConnectionSchema",
    "LiveExtensionPairRequestSchema",
    "LiveExtensionPairSchema",
    "LiveExtensionPairingCodeCreateSchema",
    "LiveExtensionPairingCodeSchema",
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
    "StarsInvoiceCreateSchema",
    "StarsInvoiceSchema",
    "TelegramAuthSchema",
    "TransactionSchema",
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
