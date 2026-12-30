# ruff: noqa: I001
from adapters.api.schemas.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.animation import (
    AnimationCreateSchema,
    AnimationSchema,
    AnimationUpdateSchema,
    UserAnimationCreateSchema,
    UserAnimationUpdateSchema,
)
from adapters.api.schemas.character import (
    CharacterCreateSchema,
    CharacterSchema,
    CharacterUpdateSchema,
    UserCharacterCreateSchema,
    UserCharacterUpdateSchema,
)
from adapters.api.schemas.collection import (
    CollectionCreateSchema,
    CollectionSchema,
    CollectionUpdateSchema,
    PublicCollectionSchema,
    UserCollectionCreateSchema,
    UserCollectionUpdateSchema,
)
from adapters.api.schemas.overlay import (
    OverlayCreateSchema,
    OverlaySchema,
    OverlayUpdateSchema,
    PublicOverlaySchema,
    UserOverlayCreateSchema,
    UserOverlayUpdateSchema,
)
from adapters.api.schemas.admin import (
    AdminCreateSchema,
    AdminSchema,
    AdminUpdateSchema,
)
from adapters.api.schemas.auth import (
    AdminLoginSchema,
    ChangePasswordSchema,
    GoogleAuthSchema,
    TelegramAuthSchema,
)
from adapters.api.schemas.generation import (
    GenerationCreateSchema,
    GenerationSchema,
    GenerationUpdateSchema,
    UserGenerationCreateSchema,
    UserGenerationUpdateSchema,
)
from adapters.api.schemas.live_channel import (
    LiveChannelCreateSchema,
    LiveChannelSchema,
    LiveChannelUpdateSchema,
    UserLiveChannelCreateSchema,
    UserLiveChannelUpdateSchema,
)
from adapters.api.schemas.live_event import (
    LiveEventCreateSchema,
    LiveEventSchema,
    LiveEventUpdateSchema,
)
from adapters.api.schemas.live_trigger import (
    LiveTriggerCreateSchema,
    LiveTriggerSchema,
    LiveTriggerUpdateSchema,
    UserLiveTriggerCreateSchema,
    UserLiveTriggerUpdateSchema,
)
from adapters.api.schemas.payment import (
    PaymentSchema,
    StarsInvoiceCreateSchema,
    StarsInvoiceSchema,
)
from adapters.api.schemas.stream_session import (
    StreamSessionCreateSchema,
    StreamSessionSchema,
    StreamSessionUpdateSchema,
    UserStreamSessionCreateSchema,
    UserStreamSessionUpdateSchema,
)
from adapters.api.schemas.transaction import TransactionSchema
from adapters.api.schemas.user import (
    UserCreateSchema,
    UserProfileUpdateSchema,
    UserSchema,
    UserUpdateSchema,
)
from adapters.api.schemas.wallet import (
    WalletAdjustmentSchema,
    WalletSchema,
)

__all__ = [
    "AdminCreateSchema",
    "AdminLoginSchema",
    "AdminSchema",
    "AdminUpdateSchema",
    "AnimationCreateSchema",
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
    "GenerationSchema",
    "GenerationUpdateSchema",
    "GoogleAuthSchema",
    "LiveChannelCreateSchema",
    "LiveChannelSchema",
    "LiveChannelUpdateSchema",
    "LiveEventCreateSchema",
    "LiveEventSchema",
    "LiveEventUpdateSchema",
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
    "StreamSessionCreateSchema",
    "StreamSessionSchema",
    "StreamSessionUpdateSchema",
    "TelegramAuthSchema",
    "TransactionSchema",
    "UserAnimationCreateSchema",
    "UserAnimationUpdateSchema",
    "UserCharacterCreateSchema",
    "UserCharacterUpdateSchema",
    "UserCollectionCreateSchema",
    "UserCollectionUpdateSchema",
    "UserCreateSchema",
    "UserGenerationCreateSchema",
    "UserGenerationUpdateSchema",
    "UserLiveChannelCreateSchema",
    "UserLiveChannelUpdateSchema",
    "UserLiveTriggerCreateSchema",
    "UserLiveTriggerUpdateSchema",
    "UserOverlayCreateSchema",
    "UserOverlayUpdateSchema",
    "UserProfileUpdateSchema",
    "UserSchema",
    "UserStreamSessionCreateSchema",
    "UserStreamSessionUpdateSchema",
    "UserUpdateSchema",
    "WalletAdjustmentSchema",
    "WalletSchema",
]
