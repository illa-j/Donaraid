from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid7

import pytest

from adapters.database.models import (
    LiveEventModel,
    LiveTriggerModel,
    OverlayActionModel,
    OverlayModel,
)
from domain.enums import LiveEventType, LivePlatform
from domain.exceptions import NumberValidationError, TextValidationError
from domain.security import TokenManager


def test_overlay_model_validates_token_and_hash_formats() -> None:
    base = {
        "id": uuid7(),
        "user_id": uuid7(),
        "character_id": uuid7(),
        "channel_id": uuid7(),
    }
    model = OverlayModel(**base, token="a" * 32)
    assert model.token == "a" * 32

    with pytest.raises(TextValidationError):
        OverlayModel(**base, token="a" * 31 + "!")
    with pytest.raises(TextValidationError):
        OverlayModel(
            **base,
            token="a" * 32,
            ingest_token_hash="z" * 64,
        )
    model.ingest_token_hash = TokenManager.hash_token("token")
    assert model.ingest_token_hash == TokenManager.hash_token("token")


def test_live_trigger_model_normalizes_key_and_bounds_priority() -> None:
    model = LiveTriggerModel(
        id=uuid7(),
        user_id=uuid7(),
        character_id=uuid7(),
        platform=LivePlatform.TIKTOK_LIVE,
        event_type=LiveEventType.GIFT,
        event_key="  ROSE  ",
        event_name="  Rose  ",
        line="Hi",
        priority=-(2**31),
        queue_ttl_seconds=0,
    )
    assert model.event_key == "rose"
    assert model.event_name == "Rose"

    with pytest.raises(TextValidationError):
        LiveTriggerModel(
            id=uuid7(),
            user_id=uuid7(),
            character_id=uuid7(),
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            event_key="   ",
            event_name="Rose",
            line="Hi",
        )
    with pytest.raises(NumberValidationError):
        LiveTriggerModel(
            id=uuid7(),
            user_id=uuid7(),
            character_id=uuid7(),
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            event_key="rose",
            event_name="Rose",
            line="Hi",
            priority=2**31,
        )
    with pytest.raises(NumberValidationError):
        LiveTriggerModel(
            id=uuid7(),
            user_id=uuid7(),
            character_id=uuid7(),
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            event_key="rose",
            event_name="Rose",
            line="Hi",
            queue_ttl_seconds=2**31,
        )


def test_live_event_model_validates_key_and_currency() -> None:
    model = LiveEventModel(
        id=uuid7(),
        overlay_id=uuid7(),
        platform=LivePlatform.TIKTOK_LIVE,
        event_type=LiveEventType.GIFT,
        event_key="  ROSE  ",
        event_name="  Rose  ",
        occurred_at=__import__("datetime").datetime.now(__import__("datetime").UTC),
        amount=Decimal("1.00"),
        currency="USD",
    )
    assert model.event_key == "rose"
    assert model.event_name == "Rose"
    assert model.currency == "USD"

    for currency in ("usd", "US", "USDT!"):
        with pytest.raises(TextValidationError):
            LiveEventModel(
                id=uuid7(),
                overlay_id=uuid7(),
                platform=LivePlatform.TIKTOK_LIVE,
                event_type=LiveEventType.GIFT,
                event_key="rose",
                event_name="Rose",
                occurred_at=datetime.now(UTC),
                amount=Decimal("1.00"),
                currency=currency,
            )
    with pytest.raises(NumberValidationError):
        LiveEventModel(
            id=uuid7(),
            overlay_id=uuid7(),
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            event_key="rose",
            event_name="Rose",
            occurred_at=datetime.now(UTC),
            quantity=2**31,
        )
    with pytest.raises(NumberValidationError):
        LiveEventModel(
            id=uuid7(),
            overlay_id=uuid7(),
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            event_key="rose",
            event_name="Rose",
            occurred_at=datetime.now(UTC),
            coin_value=2**63,
        )


def test_overlay_action_model_bounds_priority_and_line() -> None:
    base = {
        "id": uuid7(),
        "overlay_id": uuid7(),
        "event_id": uuid7(),
        "trigger_id": uuid7(),
        "animation_id": None,
        "line": "Hello",
    }
    model = OverlayActionModel(**base, priority=2**31 - 1)
    assert model.priority == 2**31 - 1
    with pytest.raises(NumberValidationError):
        OverlayActionModel(**base, priority=-(2**31) - 1)
    with pytest.raises(TextValidationError):
        OverlayActionModel(**{**base, "line": "x" * 501})
