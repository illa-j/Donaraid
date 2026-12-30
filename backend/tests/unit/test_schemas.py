from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid7

import pytest
from pydantic import ValidationError

from adapters.schemas.api import (
    AdminCreateSchema,
    AdminUpdateSchema,
    AnimationCreateSchema,
    AnimationGenerationCreateSchema,
    ChangePasswordSchema,
    CharacterCreateSchema,
    CharacterGenerationCreateSchema,
    GenerationCreateSchema,
    GoogleAuthSchema,
    LiveEventIngestSchema,
    LiveEventSchema,
    LiveTriggerCreateSchema,
    OverlayCreateSchema,
    PaymentSchema,
    PublicCollectionSchema,
    StarsInvoiceCreateSchema,
    TelegramAuthSchema,
    TransactionSchema,
    UserAnimationCreateSchema,
    UserCharacterCreateSchema,
    UserCollectionCreateSchema,
    UserCreateSchema,
    UserLiveChannelCreateSchema,
    UserLiveTriggerCreateSchema,
    UserOverlayCreateSchema,
    UserOverlayUpdateSchema,
    UserProfileUpdateSchema,
    UserUpdateSchema,
    WalletAdjustmentSchema,
)

VALID_TELEGRAM_HASH = "a" * 64


def test_admin_schema_validation() -> None:
    admin = AdminCreateSchema(username="  root-admin  ", password="StrongPass1")
    assert admin.username == "root-admin"

    with pytest.raises(ValidationError):
        AdminCreateSchema(username="a", password="StrongPass1")
    with pytest.raises(ValidationError):
        AdminCreateSchema(username="bad_name!", password="StrongPass1")
    with pytest.raises(ValidationError):
        AdminCreateSchema(username="root", password="weak")
    with pytest.raises(ValidationError):
        AdminCreateSchema(username="root", password="alllowercase1")
    with pytest.raises(ValidationError):
        AdminUpdateSchema.model_validate({})
    with pytest.raises(ValidationError):
        AdminUpdateSchema.model_validate({"username": None})


def test_telegram_auth_schema_validation() -> None:
    payload = TelegramAuthSchema.model_validate(
        {
            "id": 123,
            "first_name": "Alice",
            "auth_date": 0,
            "hash": VALID_TELEGRAM_HASH,
        }
    )
    assert payload.id == 123

    with pytest.raises(ValidationError):
        TelegramAuthSchema.model_validate(
            {
                "id": 0,
                "first_name": "Alice",
                "auth_date": 0,
                "hash": VALID_TELEGRAM_HASH,
            }
        )
    with pytest.raises(ValidationError):
        TelegramAuthSchema.model_validate(
            {
                "id": 123,
                "first_name": "Alice",
                "auth_date": -1,
                "hash": VALID_TELEGRAM_HASH,
            }
        )
    with pytest.raises(ValidationError):
        TelegramAuthSchema.model_validate(
            {
                "id": 123,
                "first_name": "Alice",
                "auth_date": 0,
                "hash": "not-a-hash",
            }
        )


def test_user_schema_validation() -> None:
    with pytest.raises(ValidationError):
        UserCreateSchema(first_name="Alice")
    with pytest.raises(ValidationError):
        UserCreateSchema(first_name="Alice", google_email="not-an-email", telegram_id=1)
    with pytest.raises(ValidationError):
        UserCreateSchema(
            first_name="Alice",
            telegram_id=1,
            photo_url="ftp://cdn.example/avatar.jpg",
        )
    with pytest.raises(ValidationError):
        UserCreateSchema(first_name="   ", telegram_id=1)
    with pytest.raises(ValidationError):
        UserProfileUpdateSchema.model_validate({})
    with pytest.raises(ValidationError):
        UserProfileUpdateSchema.model_validate({"first_name": None})
    with pytest.raises(ValidationError):
        UserProfileUpdateSchema.model_validate({"is_blocked": True})


def test_content_schema_urls_and_lengths() -> None:
    character = CharacterCreateSchema.model_validate(
        {
            "user_id": "00000000-0000-0000-0000-000000000001",
            "name": " Hero ",
            "model_url": " https://cdn.example/model.glb ",
        }
    )
    assert character.name == "Hero"
    assert character.model_url == "https://cdn.example/model.glb"

    with pytest.raises(ValidationError):
        CharacterCreateSchema.model_validate(
            {
                "user_id": "00000000-0000-0000-0000-000000000001",
                "name": "Hero",
                "model_url": "ftp://cdn.example/model.glb",
            }
        )
    with pytest.raises(ValidationError):
        CharacterCreateSchema.model_validate(
            {
                "user_id": "00000000-0000-0000-0000-000000000001",
                "name": "x" * 101,
                "model_url": "https://cdn.example/model.glb",
            }
        )
    with pytest.raises(ValidationError):
        AnimationCreateSchema.model_validate(
            {
                "character_id": "00000000-0000-0000-0000-000000000001",
                "name": "Wave",
                "file_url": "https://cdn.example/wave.glb",
                "duration_ms": -1,
            }
        )


def test_generation_schema_validation() -> None:
    with pytest.raises(ValidationError):
        GenerationCreateSchema.model_validate(
            {
                "user_id": "00000000-0000-0000-0000-000000000001",
                "type": "character",
                "credits_spent": -1,
            }
        )
    with pytest.raises(ValidationError):
        GenerationCreateSchema.model_validate(
            {
                "user_id": "00000000-0000-0000-0000-000000000001",
                "type": "character",
                "input_image_url": "bad-url",
            }
        )
    with pytest.raises(ValidationError):
        GenerationCreateSchema.model_validate(
            {
                "user_id": "00000000-0000-0000-0000-000000000001",
                "type": "character",
                "completed_at": "2026-01-01T00:00:00",
            }
        )


def test_live_trigger_and_event_schema_validation() -> None:
    base_trigger = {
        "user_id": "00000000-0000-0000-0000-000000000001",
        "character_id": "00000000-0000-0000-0000-000000000002",
        "platform": "tiktok_live",
        "event_type": "gift",
        "event_key": "rose",
        "event_name": "Rose",
    }
    with pytest.raises(ValidationError):
        LiveTriggerCreateSchema.model_validate(base_trigger)
    created_trigger = LiveTriggerCreateSchema.model_validate(
        {**base_trigger, "line": "Hello"}
    )
    assert created_trigger.queue_ttl_seconds == 60
    with pytest.raises(ValidationError):
        LiveTriggerCreateSchema.model_validate(
            {**base_trigger, "line": "Hello", "queue_ttl_seconds": -1}
        )

    now = datetime.now(UTC)
    base_event = {
        "event_id": "event-1",
        "type": "gift",
        "event_key": "rose",
        "event_name": "Rose",
        "occurred_at": now,
    }
    ingest = LiveEventIngestSchema.model_validate(
        {**base_event, "amount": "10.00", "currency": "USD"}
    )
    incoming = ingest.to_incoming()
    assert incoming.external_event_id == "event-1"
    assert incoming.event_type.value == "gift"
    assert incoming.event_key == "rose"
    with pytest.raises(ValidationError):
        LiveEventIngestSchema.model_validate({**base_event, "amount": "10.00"})
    with pytest.raises(ValidationError):
        LiveEventIngestSchema.model_validate(
            {**base_event, "amount": "10.001", "currency": "USD"}
        )
    with pytest.raises(ValidationError):
        LiveEventIngestSchema.model_validate({**base_event, "currency": "USD"})
    with pytest.raises(ValidationError):
        LiveEventIngestSchema.model_validate({**base_event, "type": "subscription"})
    assert (
        LiveEventSchema.model_validate(
            {
                "id": "00000000-0000-0000-0000-000000000003",
                "overlay_id": "00000000-0000-0000-0000-000000000002",
                "platform": "tiktok_live",
                "event_type": "gift",
                "event_key": "rose",
                "event_name": "Rose",
                "status": "queued",
                "occurred_at": now,
            }
        ).status.value
        == "queued"
    )


def test_overlay_schema_validation() -> None:
    base = {
        "user_id": "00000000-0000-0000-0000-000000000001",
        "character_id": "00000000-0000-0000-0000-000000000002",
        "channel_id": "00000000-0000-0000-0000-000000000003",
    }
    with pytest.raises(ValidationError):
        OverlayCreateSchema.model_validate({**base, "token": "short"})
    with pytest.raises(ValidationError):
        OverlayCreateSchema.model_validate({**base, "token": "a" * 31 + "!"})
    with pytest.raises(ValidationError):
        OverlayCreateSchema.model_validate(
            {
                "user_id": base["user_id"],
                "character_id": base["character_id"],
            }
        )
    with pytest.raises(ValidationError):
        UserOverlayUpdateSchema.model_validate({"channel_id": None})
    assert OverlayCreateSchema.model_validate(base).channel_id == UUID(
        base["channel_id"]
    )


def test_payment_wallet_transaction_schema_validation() -> None:
    with pytest.raises(ValidationError):
        StarsInvoiceCreateSchema(credits=0)
    with pytest.raises(ValidationError):
        StarsInvoiceCreateSchema(credits=10_001)

    user_id = "00000000-0000-0000-0000-000000000001"
    with pytest.raises(ValidationError):
        WalletAdjustmentSchema.model_validate({"amount": 0, "reason": "fix"})
    with pytest.raises(ValidationError):
        WalletAdjustmentSchema.model_validate({"amount": -(2**63), "reason": "fix"})
    with pytest.raises(ValidationError):
        WalletAdjustmentSchema.model_validate({"amount": 10, "reason": "   "})
    assert (
        WalletAdjustmentSchema.model_validate({"amount": -10, "reason": " fix "}).reason
        == "fix"
    )
    assert (
        PaymentSchema.model_validate(
            {
                "id": user_id,
                "user_id": user_id,
                "credits": 10,
                "stars_amount": 10,
                "payload": "payload",
                "status": "pending",
            }
        ).status.value
        == "pending"
    )

    base_transaction = {
        "id": user_id,
        "wallet_id": "00000000-0000-0000-0000-000000000002",
        "balance_after": 10,
    }
    with pytest.raises(ValidationError):
        TransactionSchema.model_validate(
            {**base_transaction, "type": "top_up", "amount": 0}
        )
    with pytest.raises(ValidationError):
        TransactionSchema.model_validate(
            {**base_transaction, "type": "top_up", "amount": -10}
        )
    with pytest.raises(ValidationError):
        TransactionSchema.model_validate(
            {**base_transaction, "type": "spend", "amount": 10}
        )
    with pytest.raises(ValidationError):
        TransactionSchema.model_validate(
            {
                **base_transaction,
                "type": "adjustment",
                "amount": 1,
                "balance_after": -1,
            }
        )
    assert (
        TransactionSchema.model_validate(
            {**base_transaction, "type": "spend", "amount": -5}
        ).amount
        == -5
    )


def test_strict_scalar_types_and_integer_bounds() -> None:
    user_id = "00000000-0000-0000-0000-000000000001"
    character_id = "00000000-0000-0000-0000-000000000002"
    with pytest.raises(ValidationError):
        CharacterCreateSchema.model_validate(
            {
                "user_id": user_id,
                "name": "Hero",
                "model_url": "https://cdn.example/model.glb",
                "is_public": 1,
            }
        )
    with pytest.raises(ValidationError):
        AdminCreateSchema.model_validate(
            {
                "username": "root",
                "password": "StrongPass1",
                "is_owner": "false",
            }
        )
    with pytest.raises(ValidationError):
        StarsInvoiceCreateSchema.model_validate({"credits": "100"})
    with pytest.raises(ValidationError):
        StarsInvoiceCreateSchema.model_validate({"credits": 2**31})
    with pytest.raises(ValidationError):
        UserCreateSchema.model_validate({"first_name": "Alice", "telegram_id": "123"})
    with pytest.raises(ValidationError):
        UserCreateSchema.model_validate({"first_name": "Alice", "telegram_id": 2**63})
    with pytest.raises(ValidationError):
        AnimationCreateSchema.model_validate(
            {
                "character_id": character_id,
                "name": "Wave",
                "file_url": "https://cdn.example/wave.glb",
                "duration_ms": 2**31,
            }
        )
    with pytest.raises(ValidationError):
        GenerationCreateSchema.model_validate(
            {
                "user_id": user_id,
                "type": "character",
                "seed": 2**63,
            }
        )
    with pytest.raises(ValidationError):
        WalletAdjustmentSchema.model_validate({"amount": 2**63, "reason": "fix"})
    with pytest.raises(ValidationError):
        WalletAdjustmentSchema.model_validate({"amount": 10, "reason": "x" * 256})


def test_strict_text_formats_and_dates() -> None:
    user_id = "00000000-0000-0000-0000-000000000001"

    with pytest.raises(ValidationError):
        CharacterCreateSchema.model_validate(
            {
                "user_id": user_id,
                "name": "Hero\nEvil",
                "model_url": "https://cdn.example/model.glb",
            }
        )
    for url in (
        "https://user:pass@cdn.example/model.glb",
        "https://cdn.example/my model.glb",
        "https://cdn.example:99999/model.glb",
    ):
        with pytest.raises(ValidationError):
            CharacterCreateSchema.model_validate(
                {
                    "user_id": user_id,
                    "name": "Hero",
                    "model_url": url,
                }
            )
    for email in (
        "a..b@example.com",
        "a@example",
        "a@example.c",
        "a@example..com",
    ):
        with pytest.raises(ValidationError):
            UserCreateSchema.model_validate(
                {
                    "first_name": "Alice",
                    "google_sub": "sub",
                    "google_email": email,
                }
            )
    with pytest.raises(ValidationError):
        UserCreateSchema.model_validate(
            {
                "first_name": "Alice",
                "google_email": "alice@example.com",
            }
        )
    with pytest.raises(ValidationError):
        UserCreateSchema.model_validate(
            {
                "first_name": "Alice",
                "telegram_id": 1,
                "username": "bad name",
            }
        )
    with pytest.raises(ValidationError):
        UserCreateSchema.model_validate(
            {
                "first_name": "Alice",
                "telegram_id": 1,
                "language_code": "EN",
            }
        )
    with pytest.raises(ValidationError):
        TelegramAuthSchema.model_validate(
            {
                "id": 123,
                "first_name": "Alice",
                "auth_date": 0,
                "hash": "A" * 64,
            }
        )
    with pytest.raises(ValidationError):
        TelegramAuthSchema.model_validate(
            {
                "id": 123,
                "first_name": "Alice",
                "username": "bad name",
                "auth_date": 0,
                "hash": VALID_TELEGRAM_HASH,
            }
        )
    with pytest.raises(ValidationError):
        TelegramAuthSchema.model_validate(
            {
                "id": 123,
                "first_name": "Alice",
                "language_code": "english",
                "auth_date": 0,
                "hash": VALID_TELEGRAM_HASH,
            }
        )
    with pytest.raises(ValidationError):
        ChangePasswordSchema.model_validate(
            {
                "current_password": "StrongPass1",
                "new_password": "StrongPass1",
            }
        )
    with pytest.raises(ValidationError):
        TelegramAuthSchema.model_validate(
            {
                "id": 123,
                "first_name": "Alice",
                "auth_date": 2**63,
                "hash": VALID_TELEGRAM_HASH,
            }
        )


def test_live_event_money_validation() -> None:
    now = datetime.now(UTC)
    base_event = {
        "type": "gift",
        "event_key": "rose",
        "event_name": "Rose",
        "occurred_at": now,
    }
    for currency in ("usd", "US", "USDT!"):
        with pytest.raises(ValidationError):
            LiveEventIngestSchema.model_validate(
                {
                    **base_event,
                    "amount": "10.00",
                    "currency": currency,
                }
            )
    with pytest.raises(ValidationError):
        LiveEventIngestSchema.model_validate(
            {
                **base_event,
                "amount": Decimal("NaN"),
                "currency": "USD",
            }
        )
    with pytest.raises(ValidationError):
        LiveEventIngestSchema.model_validate({**base_event, "coin_value": -1})
    with pytest.raises(ValidationError):
        LiveEventIngestSchema.model_validate({**base_event, "coin_value": 2**63})
    with pytest.raises(ValidationError):
        LiveEventIngestSchema.model_validate({**base_event, "quantity": 2**31})


USER_ID = "00000000-0000-0000-0000-000000000001"
CHARACTER_ID = "00000000-0000-0000-0000-000000000002"
CHANNEL_ID = "00000000-0000-0000-0000-000000000003"
OVERLAY_ID = "00000000-0000-0000-0000-000000000004"


def test_user_create_schemas_have_no_user_id_field() -> None:
    cases = [
        (
            UserCharacterCreateSchema,
            {"name": "Hero", "model_url": "https://cdn.example/model.glb"},
        ),
        (
            UserAnimationCreateSchema,
            {
                "character_id": CHARACTER_ID,
                "name": "Wave",
                "file_url": "https://cdn.example/wave.glb",
            },
        ),
        (UserCollectionCreateSchema, {"name": "Favorites"}),
        (
            CharacterGenerationCreateSchema,
            {
                "type": "character",
                "provider": "hunyuan",
                "prompt": "Hero",
                "input_image_url": "https://cdn.example/ref.png",
            },
        ),
        (
            AnimationGenerationCreateSchema,
            {
                "type": "animation",
                "prompt": "Wave",
                "character_id": CHARACTER_ID,
                "duration_seconds": 3,
                "clip_name": "wave",
                "is_loop": False,
            },
        ),
        (
            UserLiveChannelCreateSchema,
            {"platform": "tiktok_live", "external_channel_id": "channel-1"},
        ),
        (
            UserOverlayCreateSchema,
            {"character_id": CHARACTER_ID, "channel_id": CHANNEL_ID},
        ),
        (
            UserLiveTriggerCreateSchema,
            {
                "character_id": CHARACTER_ID,
                "platform": "tiktok_live",
                "event_type": "gift",
                "event_key": "rose",
                "event_name": "Rose",
                "line": "Aww",
            },
        ),
    ]
    for schema_class, payload in cases:
        assert schema_class.model_validate(payload) is not None
        with pytest.raises(ValidationError):
            schema_class.model_validate({**payload, "user_id": USER_ID})


def test_public_collection_schema() -> None:
    schema = PublicCollectionSchema.model_validate(
        {
            "id": USER_ID,
            "user_id": USER_ID,
            "name": "Public",
            "description": None,
            "is_public": True,
            "created_at": None,
            "updated_at": None,
            "characters": [
                {
                    "id": CHARACTER_ID,
                    "user_id": USER_ID,
                    "name": "Hero",
                    "description": None,
                    "model_url": "https://cdn.example/model.glb",
                    "preview_url": None,
                    "is_public": True,
                    "created_at": None,
                    "updated_at": None,
                }
            ],
        }
    )
    assert schema.characters[0].id == UUID(CHARACTER_ID)
    with pytest.raises(ValidationError):
        PublicCollectionSchema.model_validate(
            {
                **schema.model_dump(),
                "extra": "nope",
            }
        )


def test_auth_and_update_schema_edges() -> None:
    with pytest.raises(ValidationError):
        GoogleAuthSchema(credential="token with space")
    with pytest.raises(ValidationError):
        UserUpdateSchema.model_validate({"telegram_id": None, "google_sub": None})
    with pytest.raises(ValidationError):
        UserUpdateSchema.model_validate(
            {"google_sub": None, "google_email": "a@example.com"}
        )
    with pytest.raises(ValidationError):
        UserProfileUpdateSchema.model_validate({"username": "bad name"})

    assert (
        UserOverlayUpdateSchema.model_validate(
            {"channel_id": str(uuid7()), "is_active": False}
        ).is_active
        is False
    )


def test_transaction_and_live_trigger_remaining_schema_branches() -> None:
    wallet_id = "00000000-0000-0000-0000-000000000001"
    base = {
        "id": "00000000-0000-0000-0000-000000000002",
        "wallet_id": wallet_id,
        "balance_after": 10,
    }
    for transaction_type in ("refund", "bonus"):
        assert (
            TransactionSchema.model_validate(
                {**base, "type": transaction_type, "amount": 5}
            ).amount
            == 5
        )
    assert (
        TransactionSchema.model_validate(
            {**base, "type": "adjustment", "amount": -5}
        ).amount
        == -5
    )
    with pytest.raises(ValidationError):
        TransactionSchema.model_validate({**base, "type": "adjustment", "amount": 0})
    with pytest.raises(ValidationError):
        TransactionSchema.model_validate({**base, "type": "refund", "amount": -5})
    with pytest.raises(ValidationError):
        TransactionSchema.model_validate({**base, "type": "spend", "amount": 0})

    trigger_base = {
        "character_id": "00000000-0000-0000-0000-000000000002",
        "platform": "tiktok_live",
        "event_type": "gift",
        "event_key": "rose",
        "event_name": "Rose",
    }
    with pytest.raises(ValidationError):
        UserLiveTriggerCreateSchema.model_validate(trigger_base)
    assert (
        UserLiveTriggerCreateSchema.model_validate({**trigger_base, "line": "Aww"}).line
        == "Aww"
    )
    assert (
        UserLiveTriggerCreateSchema.model_validate(
            {
                **trigger_base,
                "animation_id": "00000000-0000-0000-0000-000000000003",
            }
        ).animation_id
        is not None
    )
