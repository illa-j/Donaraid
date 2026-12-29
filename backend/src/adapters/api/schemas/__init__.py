from adapters.api.schemas.admin import (
    AdminCreateSchema,
    AdminSchema,
    AdminUpdateSchema,
)
from adapters.api.schemas.animation import (
    AnimationCreateSchema,
    AnimationSchema,
    AnimationUpdateSchema,
    UserAnimationCreateSchema,
)
from adapters.api.schemas.auth import (
    AdminLoginSchema,
    ChangePasswordSchema,
    GoogleAuthSchema,
    RefreshTokenSchema,
    TelegramAuthSchema,
    TokenResponseSchema,
)
from adapters.api.schemas.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.character import (
    CharacterCreateSchema,
    CharacterSchema,
    CharacterUpdateSchema,
    UserCharacterCreateSchema,
)
from adapters.api.schemas.collection import (
    CollectionCreateSchema,
    CollectionSchema,
    CollectionUpdateSchema,
    PublicCollectionSchema,
    UserCollectionCreateSchema,
)
from adapters.api.schemas.generation import (
    GenerationCreateSchema,
    GenerationSchema,
    GenerationUpdateSchema,
    UserGenerationCreateSchema,
)
from adapters.api.schemas.live_channel import (
    LiveChannelCreateSchema,
    LiveChannelSchema,
    LiveChannelUpdateSchema,
    UserLiveChannelCreateSchema,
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
)
from adapters.api.schemas.overlay import (
    OverlayCreateSchema,
    OverlaySchema,
    OverlayUpdateSchema,
    UserOverlayCreateSchema,
)
from adapters.api.schemas.payment import (
    PaymentCreateSchema,
    PaymentSchema,
    PaymentUpdateSchema,
    StarsInvoiceCreateSchema,
    StarsInvoiceSchema,
)
from adapters.api.schemas.stream_session import (
    StreamSessionCreateSchema,
    StreamSessionSchema,
    StreamSessionUpdateSchema,
    UserStreamSessionCreateSchema,
)
from adapters.api.schemas.transaction import (
    TransactionCreateSchema,
    TransactionSchema,
    TransactionUpdateSchema,
)
from adapters.api.schemas.user import (
    UserCreateSchema,
    UserProfileUpdateSchema,
    UserSchema,
    UserUpdateSchema,
)
from adapters.api.schemas.wallet import (
    WalletCreateSchema,
    WalletSchema,
    WalletUpdateSchema,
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
    "PaymentCreateSchema",
    "PaymentSchema",
    "PaymentUpdateSchema",
    "RefreshTokenSchema",
    "StarsInvoiceCreateSchema",
    "StarsInvoiceSchema",
    "StreamSessionCreateSchema",
    "StreamSessionSchema",
    "StreamSessionUpdateSchema",
    "TelegramAuthSchema",
    "TokenResponseSchema",
    "TransactionCreateSchema",
    "TransactionSchema",
    "TransactionUpdateSchema",
    "UserCreateSchema",
    "UserProfileUpdateSchema",
    "UserSchema",
    "UserUpdateSchema",
    "WalletCreateSchema",
    "WalletSchema",
    "WalletUpdateSchema",
    "PublicCollectionSchema",
    "UserAnimationCreateSchema",
    "UserCharacterCreateSchema",
    "UserCollectionCreateSchema",
    "UserGenerationCreateSchema",
    "UserLiveChannelCreateSchema",
    "UserLiveTriggerCreateSchema",
    "UserOverlayCreateSchema",
    "UserStreamSessionCreateSchema",
]
