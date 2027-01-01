import secrets
from uuid import UUID, uuid7

from adapters.api.schemas.api import (
    AnimationCreateSchema,
    CharacterCreateSchema,
    CollectionCreateSchema,
    GenerationCreateSchema,
    LiveChannelCreateSchema,
    LiveTriggerCreateSchema,
    OverlayCreateSchema,
    UserAnimationCreateSchema,
    UserCharacterCreateSchema,
    UserCollectionCreateSchema,
    UserLiveChannelCreateSchema,
    UserLiveTriggerCreateSchema,
    UserOverlayCreateSchema,
)
from domain.entities import (
    Animation,
    Character,
    Collection,
    Generation,
    LiveChannel,
    LiveTrigger,
    Overlay,
)


def build_animation(payload: AnimationCreateSchema) -> Animation:
    return Animation(id=uuid7(), **payload.model_dump())


def build_user_animation(payload: UserAnimationCreateSchema, _: UUID) -> Animation:
    return Animation(id=uuid7(), **payload.model_dump())


def build_character(payload: CharacterCreateSchema) -> Character:
    return Character(id=uuid7(), **payload.model_dump())


def build_user_character(
    payload: UserCharacterCreateSchema, user_id: UUID
) -> Character:
    return Character(id=uuid7(), user_id=user_id, **payload.model_dump())


def build_collection(payload: CollectionCreateSchema) -> Collection:
    return Collection(id=uuid7(), **payload.model_dump())


def build_user_collection(
    payload: UserCollectionCreateSchema, user_id: UUID
) -> Collection:
    return Collection(id=uuid7(), user_id=user_id, **payload.model_dump())


def build_live_channel(payload: LiveChannelCreateSchema) -> LiveChannel:
    return LiveChannel(id=uuid7(), **payload.model_dump())


def build_user_live_channel(
    payload: UserLiveChannelCreateSchema, user_id: UUID
) -> LiveChannel:
    return LiveChannel(id=uuid7(), user_id=user_id, **payload.model_dump())


def build_live_trigger(payload: LiveTriggerCreateSchema) -> LiveTrigger:
    return LiveTrigger(id=uuid7(), **payload.model_dump())


def build_user_live_trigger(
    payload: UserLiveTriggerCreateSchema, user_id: UUID
) -> LiveTrigger:
    return LiveTrigger(id=uuid7(), user_id=user_id, **payload.model_dump())


def build_overlay(payload: OverlayCreateSchema) -> Overlay:
    data = payload.model_dump()
    token = data.pop("token") or secrets.token_urlsafe(32)
    return Overlay(id=uuid7(), token=token, **data)


def build_user_overlay(payload: UserOverlayCreateSchema, user_id: UUID) -> Overlay:
    return Overlay(
        id=uuid7(),
        user_id=user_id,
        token=secrets.token_urlsafe(32),
        **payload.model_dump(),
    )


def build_generation(payload: GenerationCreateSchema) -> Generation:
    return Generation(id=uuid7(), **payload.model_dump())
