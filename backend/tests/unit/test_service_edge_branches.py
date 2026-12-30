from unittest.mock import AsyncMock
from uuid import uuid7

import pytest

from domain.entities import (
    Animation,
    Character,
    Generation,
    LiveChannel,
    LiveTrigger,
    Overlay,
    StreamSession,
)
from domain.enums import (
    GenerationType,
    LiveEventType,
    LivePlatform,
    StreamStatus,
)
from domain.exceptions import NotFoundError, ValidationError
from domain.services import (
    AnimationService,
    CharacterService,
    CrudService,
    GenerationService,
    LiveTriggerService,
    OverlayService,
    StreamSessionService,
    WalletService,
)


async def test_crud_service_rolls_back_on_errors() -> None:
    repository = AsyncMock()
    uow = AsyncMock()
    service = CrudService(repository, uow)
    entity = object()
    repository.create.side_effect = RuntimeError("create")
    with pytest.raises(RuntimeError):
        await service.create(entity)
    uow.rollback.assert_awaited()

    repository.get_by_id.return_value = entity
    repository.update.side_effect = RuntimeError("update")
    with pytest.raises(RuntimeError):
        await service.update(uuid7(), name="x")
    assert uow.rollback.await_count == 2


async def test_owned_and_wallet_service_not_found_and_rollback() -> None:
    repository = AsyncMock()
    uow = AsyncMock()
    service = CharacterService(repository, uow)
    user_id = uuid7()
    character = Character(
        id=uuid7(),
        user_id=user_id,
        name="Hero",
        model_url="https://cdn.example/model.glb",
    )
    repository.find_by_id_for_user.return_value = character
    repository.update.side_effect = RuntimeError("update")
    with pytest.raises(RuntimeError):
        await service.update_for_user(user_id, character.id, name="New")
    uow.rollback.assert_awaited()

    wallet_repository = AsyncMock()
    wallet_service = WalletService(wallet_repository, uow)
    wallet_repository.get_by_user_id.return_value = None
    with pytest.raises(NotFoundError):
        await wallet_service.get_for_user(user_id)


async def test_animation_and_overlay_validation_branches() -> None:
    animation_repo = AsyncMock()
    character_repo = AsyncMock()
    uow = AsyncMock()
    animation_service = AnimationService(animation_repo, character_repo, uow)
    animation = Animation(
        id=uuid7(),
        character_id=uuid7(),
        name="Wave",
        file_url="https://cdn.example/wave.glb",
    )
    character_repo.get_by_id.return_value = None
    with pytest.raises(NotFoundError):
        await animation_service.validate_create(animation)
    with pytest.raises(NotFoundError):
        await animation_service.validate_update(animation, {"character_id": uuid7()})

    overlay_repo = AsyncMock()
    overlay_service = OverlayService(overlay_repo, character_repo, animation_repo, uow)
    user_id = uuid7()
    overlay = Overlay(
        id=uuid7(),
        user_id=user_id,
        character_id=uuid7(),
        token="a" * 32,
        is_active=True,
    )
    character_repo.find_by_id_for_user.return_value = None
    with pytest.raises(NotFoundError):
        await overlay_service.validate_update(overlay, {"character_id": uuid7()})
    overlay_repo.find_by_token.return_value = overlay
    character_repo.get_by_id.return_value = None
    with pytest.raises(NotFoundError):
        await overlay_service.get_public(overlay.token)


async def test_generation_trigger_and_session_validation_branches() -> None:
    user_id = uuid7()
    character = Character(
        id=uuid7(),
        user_id=user_id,
        name="Hero",
        model_url="https://cdn.example/model.glb",
    )
    generation_repo = AsyncMock()
    char_repo = AsyncMock()
    anim_repo = AsyncMock()
    uow = AsyncMock()
    generation_service = GenerationService(generation_repo, char_repo, anim_repo, uow)
    char_repo.find_by_id_for_user.return_value = character
    anim_repo.find_by_id_for_user.return_value = None
    generation = Generation(
        id=uuid7(),
        user_id=user_id,
        type=GenerationType.ANIMATION,
        character_id=character.id,
        animation_id=uuid7(),
    )
    with pytest.raises(NotFoundError):
        await generation_service.validate_create(generation)

    trigger_service = LiveTriggerService(AsyncMock(), char_repo, anim_repo, uow)
    trigger = LiveTrigger(
        id=uuid7(),
        user_id=user_id,
        character_id=character.id,
        platform=LivePlatform.TIKTOK_LIVE,
        event_type=LiveEventType.GIFT,
        event_key="rose",
        event_name="Rose",
        line="Aww",
    )
    await trigger_service.validate_update(trigger, {"priority": 5})

    channel_repo = AsyncMock()
    overlay_repo = AsyncMock()
    session_repo = AsyncMock()
    session_service = StreamSessionService(
        session_repo, channel_repo, overlay_repo, char_repo, uow
    )
    channel_id = uuid7()
    overlay_id = uuid7()
    session = StreamSession(
        id=uuid7(),
        user_id=user_id,
        channel_id=channel_id,
        overlay_id=overlay_id,
        character_id=character.id,
        platform=LivePlatform.TIKTOK_LIVE,
        status=StreamStatus.SCHEDULED,
    )
    channel_repo.find_by_id_for_user.return_value = LiveChannel(
        id=channel_id,
        user_id=user_id,
        platform=LivePlatform.TIKTOK_LIVE,
        external_channel_id="channel-1",
    )
    overlay_repo.find_by_id_for_user.return_value = Overlay(
        id=overlay_id,
        user_id=user_id,
        character_id=character.id,
        token="b" * 32,
    )
    char_repo.find_by_id_for_user.return_value = character
    await session_service.validate_update(session, {"channel_id": channel_id})
    char_repo.find_by_id_for_user.return_value = None
    with pytest.raises(NotFoundError):
        await session_service.validate_create(session)


async def test_wallet_adjustment_validation_and_rollback() -> None:
    repository = AsyncMock()
    uow = AsyncMock()
    service = WalletService(repository, uow)
    user_id = uuid7()

    with pytest.raises(ValidationError, match="cannot be zero"):
        await service.adjust_balance(user_id, 0, reason="fix")
    with pytest.raises(ValidationError, match="reason is required"):
        await service.adjust_balance(user_id, 10, reason="   ")

    repository.credit.side_effect = RuntimeError("credit failed")
    with pytest.raises(RuntimeError, match="credit failed"):
        await service.adjust_balance(user_id, 10, reason="fix", actor_id=uuid7())
    uow.rollback.assert_awaited()

    repository.credit.side_effect = None
    wallet = type("WalletStub", (), {"balance": 10})()
    repository.get_by_user_id.return_value = wallet
    adjusted = await service.adjust_balance(user_id, -10, reason="fix")
    repository.debit.assert_awaited_once()
    assert adjusted.balance == 10
