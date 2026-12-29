from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID

import pytest
from pydantic import ValidationError

from adapters.api.schemas import (
    AdminCreateSchema,
    AdminUpdateSchema,
    AnimationCreateSchema,
    ChangePasswordSchema,
    CharacterCreateSchema,
    GenerationCreateSchema,
    GoogleAuthSchema,
    LiveEventCreateSchema,
    LiveEventUpdateSchema,
    LiveTriggerCreateSchema,
    OverlayCreateSchema,
    PaymentCreateSchema,
    PaymentUpdateSchema,
    PublicCollectionSchema,
    RefreshTokenSchema,
    StarsInvoiceCreateSchema,
    StreamSessionCreateSchema,
    StreamSessionUpdateSchema,
    TelegramAuthSchema,
    TransactionCreateSchema,
    UserAnimationCreateSchema,
    UserCharacterCreateSchema,
    UserCollectionCreateSchema,
    UserCreateSchema,
    UserGenerationCreateSchema,
    UserLiveChannelCreateSchema,
    UserLiveTriggerCreateSchema,
    UserOverlayCreateSchema,
    UserProfileUpdateSchema,
    UserStreamSessionCreateSchema,
    UserUpdateSchema,
    WalletCreateSchema,
)

VALID_TELEGRAM_HASH = "a" * 64


def test_admin_schema_validation() -> None:
    admin = AdminCreateSchema(
        username="  root-admin  ", password="StrongPass1"
    )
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
        UserCreateSchema(
            first_name="Alice", google_email="not-an-email", telegram_id=1
        )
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
    with pytest.raises(ValidationError):
        LiveTriggerCreateSchema.model_validate(
            {**base_trigger, "line": "Hello", "cooldown_seconds": -1}
        )

    now = datetime.now(UTC)
    base_event = {
        "session_id": "00000000-0000-0000-0000-000000000003",
        "platform": "tiktok_live",
        "event_type": "gift",
        "event_key": "rose",
        "event_name": "Rose",
        "occurred_at": now,
    }
    with pytest.raises(ValidationError):
        LiveEventCreateSchema.model_validate(
            {**base_event, "amount": "10.00"}
        )
    with pytest.raises(ValidationError):
        LiveEventCreateSchema.model_validate(
            {
                **base_event,
                "amount": "10.001",
                "currency": "USD",
            }
        )
    with pytest.raises(ValidationError):
        LiveEventCreateSchema.model_validate(
            {**base_event, "currency": "USD"}
        )
    with pytest.raises(ValidationError):
        LiveEventCreateSchema.model_validate(
            {
                **base_event,
                "amount": "10.00",
                "currency": "USD",
                "processed_at": now - timedelta(seconds=1),
            }
        )
    with pytest.raises(ValidationError):
        LiveEventUpdateSchema.model_validate(
            {"amount": "10.00", "currency": None}
        )


def test_overlay_and_session_schema_validation() -> None:
    with pytest.raises(ValidationError):
        OverlayCreateSchema.model_validate(
            {
                "user_id": "00000000-0000-0000-0000-000000000001",
                "character_id": "00000000-0000-0000-0000-000000000002",
                "token": "short",
            }
        )
    with pytest.raises(ValidationError):
        OverlayCreateSchema.model_validate(
            {
                "user_id": "00000000-0000-0000-0000-000000000001",
                "character_id": "00000000-0000-0000-0000-000000000002",
                "token": "a" * 31 + "!",
            }
        )
    now = datetime.now(UTC)
    base_session = {
        "user_id": "00000000-0000-0000-0000-000000000001",
        "channel_id": "00000000-0000-0000-0000-000000000002",
        "overlay_id": "00000000-0000-0000-0000-000000000003",
        "character_id": "00000000-0000-0000-0000-000000000004",
        "platform": "tiktok_live",
    }
    with pytest.raises(ValidationError):
        StreamSessionCreateSchema.model_validate(
            {
                **base_session,
                "started_at": now,
                "ended_at": now - timedelta(minutes=1),
            }
        )
    with pytest.raises(ValidationError):
        StreamSessionCreateSchema.model_validate(
            {**base_session, "started_at": "2026-01-01T00:00:00"}
        )


def test_payment_wallet_transaction_schema_validation() -> None:
    with pytest.raises(ValidationError):
        StarsInvoiceCreateSchema(credits=0)
    with pytest.raises(ValidationError):
        StarsInvoiceCreateSchema(credits=10_001)

    user_id = "00000000-0000-0000-0000-000000000001"
    now = datetime.now(UTC)
    base_payment = {
        "user_id": user_id,
        "credits": 10,
        "stars_amount": 10,
        "payload": "payload",
    }
    with pytest.raises(ValidationError):
        PaymentCreateSchema.model_validate({**base_payment, "credits": 0})
    with pytest.raises(ValidationError):
        PaymentCreateSchema.model_validate(
            {**base_payment, "refunded_at": now}
        )
    with pytest.raises(ValidationError):
        PaymentCreateSchema.model_validate(
            {
                **base_payment,
                "completed_at": now,
                "refunded_at": now - timedelta(seconds=1),
            }
        )
    with pytest.raises(ValidationError):
        PaymentUpdateSchema.model_validate({})

    with pytest.raises(ValidationError):
        WalletCreateSchema.model_validate(
            {**{"user_id": user_id}, "balance": -1}
        )

    base_transaction = {
        "wallet_id": "00000000-0000-0000-0000-000000000002",
        "balance_after": 10,
    }
    with pytest.raises(ValidationError):
        TransactionCreateSchema.model_validate(
            {**base_transaction, "type": "top_up", "amount": 0}
        )
    with pytest.raises(ValidationError):
        TransactionCreateSchema.model_validate(
            {**base_transaction, "type": "top_up", "amount": -10}
        )
    with pytest.raises(ValidationError):
        TransactionCreateSchema.model_validate(
            {**base_transaction, "type": "spend", "amount": 10}
        )
    with pytest.raises(ValidationError):
        TransactionCreateSchema.model_validate(
            {
                **base_transaction,
                "type": "adjustment",
                "amount": 1,
                "balance_after": -1,
            }
        )
    assert (
        TransactionCreateSchema.model_validate(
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
        UserCreateSchema.model_validate(
            {"first_name": "Alice", "telegram_id": "123"}
        )
    with pytest.raises(ValidationError):
        UserCreateSchema.model_validate(
            {"first_name": "Alice", "telegram_id": 2**63}
        )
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
        WalletCreateSchema.model_validate(
            {"user_id": user_id, "balance": 2**63}
        )
    with pytest.raises(ValidationError):
        TransactionCreateSchema.model_validate(
            {
                "wallet_id": character_id,
                "type": "top_up",
                "amount": 2**63,
                "balance_after": 1,
            }
        )
    with pytest.raises(ValidationError):
        TransactionCreateSchema.model_validate(
            {
                "wallet_id": character_id,
                "type": "top_up",
                "amount": "10",
                "balance_after": 1,
            }
        )
    with pytest.raises(ValidationError):
        PaymentCreateSchema.model_validate(
            {
                "user_id": user_id,
                "credits": 2**31,
                "stars_amount": 1,
                "payload": "payload",
            }
        )


def test_strict_text_formats_and_dates() -> None:
    user_id = "00000000-0000-0000-0000-000000000001"
    character_id = "00000000-0000-0000-0000-000000000002"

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


def test_payment_state_and_live_event_money_validation() -> None:
    user_id = "00000000-0000-0000-0000-000000000001"
    now = datetime.now(UTC)
    base_payment = {
        "user_id": user_id,
        "credits": 10,
        "stars_amount": 10,
        "payload": "payload",
    }
    with pytest.raises(ValidationError):
        PaymentCreateSchema.model_validate(
            {**base_payment, "status": "completed"}
        )
    with pytest.raises(ValidationError):
        PaymentCreateSchema.model_validate(
            {**base_payment, "status": "pending", "completed_at": now}
        )
    with pytest.raises(ValidationError):
        PaymentCreateSchema.model_validate(
            {
                **base_payment,
                "status": "refunded",
                "completed_at": now,
            }
        )
    refunded = PaymentCreateSchema.model_validate(
        {
            **base_payment,
            "status": "refunded",
            "completed_at": now,
            "refunded_at": now,
        }
    )
    assert refunded.status.value == "refunded"
    with pytest.raises(ValidationError):
        PaymentUpdateSchema.model_validate(
            {"status": "refunded", "refunded_at": None}
        )
    with pytest.raises(ValidationError):
        PaymentUpdateSchema.model_validate(
            {"status": "completed", "completed_at": None}
        )
    with pytest.raises(ValidationError):
        PaymentUpdateSchema.model_validate(
            {"status": "pending", "completed_at": now}
        )

    session_id = "00000000-0000-0000-0000-000000000003"
    base_event = {
        "session_id": session_id,
        "platform": "tiktok_live",
        "event_type": "gift",
        "event_key": "rose",
        "event_name": "Rose",
        "occurred_at": now,
    }
    for currency in ("usd", "US", "USDT!"):
        with pytest.raises(ValidationError):
            LiveEventCreateSchema.model_validate(
                {
                    **base_event,
                    "amount": "10.00",
                    "currency": currency,
                }
            )
    with pytest.raises(ValidationError):
        LiveEventCreateSchema.model_validate(
            {
                **base_event,
                "amount": Decimal("NaN"),
                "currency": "USD",
            }
        )
    with pytest.raises(ValidationError):
        LiveEventCreateSchema.model_validate(
            {**base_event, "coin_value": -1}
        )
    with pytest.raises(ValidationError):
        LiveEventCreateSchema.model_validate(
            {**base_event, "coin_value": 2**63}
        )
    with pytest.raises(ValidationError):
        LiveEventCreateSchema.model_validate(
            {**base_event, "quantity": 2**31}
        )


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
        (UserGenerationCreateSchema, {"type": "character"}),
        (
            UserLiveChannelCreateSchema,
            {"platform": "tiktok_live", "external_channel_id": "channel-1"},
        ),
        (UserOverlayCreateSchema, {"character_id": CHARACTER_ID}),
        (
            UserStreamSessionCreateSchema,
            {
                "channel_id": CHANNEL_ID,
                "overlay_id": OVERLAY_ID,
                "character_id": CHARACTER_ID,
                "platform": "tiktok_live",
            },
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
        RefreshTokenSchema(refresh_token="token with space")
    with pytest.raises(ValidationError):
        UserUpdateSchema.model_validate(
            {"telegram_id": None, "google_sub": None}
        )
    with pytest.raises(ValidationError):
        UserUpdateSchema.model_validate(
            {"google_sub": None, "google_email": "a@example.com"}
        )
    with pytest.raises(ValidationError):
        UserProfileUpdateSchema.model_validate({"username": "bad name"})

    now = datetime.now(UTC)
    with pytest.raises(ValidationError):
        StreamSessionUpdateSchema.model_validate(
            {
                "started_at": now,
                "ended_at": now - timedelta(seconds=1),
            }
        )
    assert StreamSessionUpdateSchema.model_validate(
        {"started_at": now, "ended_at": now + timedelta(seconds=1)}
    ).started_at == now
    with pytest.raises(ValidationError):
        PaymentUpdateSchema.model_validate(
            {
                "completed_at": now,
                "refunded_at": now - timedelta(seconds=1),
            }
        )
    assert PaymentUpdateSchema.model_validate(
        {"completed_at": now, "refunded_at": now}
    ).refunded_at == now
    with pytest.raises(ValidationError):
        LiveEventUpdateSchema.model_validate(
            {
                "occurred_at": now,
                "processed_at": now - timedelta(seconds=1),
            }
        )
    assert LiveEventUpdateSchema.model_validate(
        {"occurred_at": now, "processed_at": now}
    ).processed_at == now


def test_transaction_and_live_trigger_remaining_schema_branches() -> None:
    wallet_id = "00000000-0000-0000-0000-000000000001"
    base = {"wallet_id": wallet_id, "balance_after": 10}
    for transaction_type in ("refund", "bonus"):
        assert TransactionCreateSchema.model_validate(
            {**base, "type": transaction_type, "amount": 5}
        ).amount == 5
    assert TransactionCreateSchema.model_validate(
        {**base, "type": "adjustment", "amount": -5}
    ).amount == -5
    with pytest.raises(ValidationError):
        TransactionCreateSchema.model_validate(
            {**base, "type": "adjustment", "amount": 0}
        )
    with pytest.raises(ValidationError):
        TransactionCreateSchema.model_validate(
            {**base, "type": "refund", "amount": -5}
        )
    with pytest.raises(ValidationError):
        TransactionCreateSchema.model_validate(
            {**base, "type": "spend", "amount": 0}
        )

    from adapters.api.schemas.transaction import TransactionUpdateSchema

    with pytest.raises(ValidationError):
        TransactionUpdateSchema.model_validate({"amount": 0})
    with pytest.raises(ValidationError):
        TransactionUpdateSchema.model_validate({"type": "spend", "amount": 5})
    assert TransactionUpdateSchema.model_validate(
        {"type": "bonus", "amount": 5}
    ).amount == 5

    trigger_base = {
        "character_id": "00000000-0000-0000-0000-000000000002",
        "platform": "tiktok_live",
        "event_type": "gift",
        "event_key": "rose",
        "event_name": "Rose",
    }
    with pytest.raises(ValidationError):
        UserLiveTriggerCreateSchema.model_validate(trigger_base)
    assert UserLiveTriggerCreateSchema.model_validate(
        {**trigger_base, "line": "Aww"}
    ).line == "Aww"
    assert UserLiveTriggerCreateSchema.model_validate(
        {
            **trigger_base,
            "animation_id": "00000000-0000-0000-0000-000000000003",
        }
    ).animation_id is not None


def test_payment_create_valid_state_transitions() -> None:
    user_id = "00000000-0000-0000-0000-000000000001"
    now = datetime.now(UTC)
    base = {
        "user_id": user_id,
        "credits": 10,
        "stars_amount": 10,
        "payload": "payload",
    }
    completed = PaymentCreateSchema.model_validate(
        {**base, "status": "completed", "completed_at": now}
    )
    assert completed.status is not None
    failed = PaymentCreateSchema.model_validate(
        {**base, "status": "failed"}
    )
    assert failed.status.value == "failed"
    with pytest.raises(ValidationError):
        PaymentUpdateSchema.model_validate(
            {
                "status": "refunded",
                "completed_at": None,
                "refunded_at": now,
            }
        )
    with pytest.raises(ValidationError):
        PaymentUpdateSchema.model_validate(
            {
                "status": "refunded",
                "completed_at": now,
                "refunded_at": None,
            }
        )
