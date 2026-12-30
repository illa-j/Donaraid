from uuid import uuid7

import pytest

from adapters.database.models import (
    AdminModel,
    AnimationModel,
    CharacterModel,
    GenerationModel,
    PaymentModel,
    TransactionModel,
    WalletModel,
)
from domain.enums import GenerationType, TransactionType
from domain.exceptions import (
    NumberValidationError,
    PasswordValidationError,
    TextValidationError,
    URLValidationError,
    UsernameValidationError,
)
from domain.validators import AuthValidator, NumberValidator, TextValidator


def test_text_validator_bounds_and_trimming() -> None:
    assert (
        TextValidator.validate_text("name", "  Hero  ", min_length=1, max_length=10)
        == "Hero"
    )
    assert TextValidator.validate_text("name", None, allow_none=True) is None

    with pytest.raises(TextValidationError):
        TextValidator.validate_text("name", "   ")
    with pytest.raises(TextValidationError):
        TextValidator.validate_text("name", None)
    with pytest.raises(TextValidationError):
        TextValidator.validate_text("name", "a" * 11, max_length=10)


def test_text_validator_username_email_and_url() -> None:
    assert TextValidator.validate_username("  john-doe  ") == "john-doe"
    with pytest.raises(UsernameValidationError):
        TextValidator.validate_username("x")
    with pytest.raises(UsernameValidationError):
        TextValidator.validate_username("bad_name!")

    assert TextValidator.validate_email(" user@example.com ") == "user@example.com"
    with pytest.raises(TextValidationError):
        TextValidator.validate_email("not-an-email")

    assert (
        TextValidator.validate_url(" https://cdn.example/model.glb ")
        == "https://cdn.example/model.glb"
    )
    assert TextValidator.validate_url(None, allow_none=True) is None
    with pytest.raises(URLValidationError):
        TextValidator.validate_url("ftp://cdn.example/model.glb")
    with pytest.raises(URLValidationError):
        TextValidator.validate_url("not a url")


def test_number_validator_bounds() -> None:
    assert NumberValidator.validate_number("amount", 5, ge=1, le=10) == 5

    with pytest.raises(NumberValidationError):
        NumberValidator.validate_number("amount", 0, ge=1)
    with pytest.raises(NumberValidationError):
        NumberValidator.validate_number("amount", 11, le=10)
    with pytest.raises(NumberValidationError):
        NumberValidator.validate_number("amount", 2, ne=2)
    with pytest.raises(NumberValidationError):
        NumberValidator.validate_number("amount", 1, gt=1)
    with pytest.raises(NumberValidationError):
        NumberValidator.validate_number("amount", 1, lt=1)


def test_auth_validator_password_strength() -> None:
    assert AuthValidator.validate_password_strength("StrongPass1") == "StrongPass1"
    with pytest.raises(PasswordValidationError):
        AuthValidator.validate_password_strength("weak")


def test_orm_models_apply_validators() -> None:
    with pytest.raises(UsernameValidationError):
        AdminModel(username="a", hashed_password="hashed")

    with pytest.raises(TextValidationError):
        CharacterModel(
            user_id=uuid7(), name="   ", model_url="https://cdn.example/a.glb"
        )
    with pytest.raises(URLValidationError):
        CharacterModel(user_id=uuid7(), name="Hero", model_url="not-a-url")
    character = CharacterModel(
        user_id=uuid7(), name="  Hero  ", model_url="https://cdn.example/a.glb"
    )
    assert character.name == "Hero"

    with pytest.raises(NumberValidationError):
        WalletModel(user_id=uuid7(), balance=-1)
    with pytest.raises(NumberValidationError):
        PaymentModel(user_id=uuid7(), credits=0, stars_amount=1, payload="payload")
    with pytest.raises(TextValidationError):
        PaymentModel(user_id=uuid7(), credits=1, stars_amount=1, payload="   ")
    with pytest.raises(NumberValidationError):
        TransactionModel(
            wallet_id=uuid7(),
            type=TransactionType.TOP_UP,
            amount=0,
            balance_after=0,
        )
    with pytest.raises(NumberValidationError):
        GenerationModel(
            user_id=uuid7(),
            type=GenerationType.CHARACTER,
            credits_spent=-1,
        )
    with pytest.raises(URLValidationError):
        GenerationModel(
            user_id=uuid7(),
            type=GenerationType.CHARACTER,
            input_image_url="bad-url",
        )
    with pytest.raises(NumberValidationError):
        AnimationModel(
            character_id=uuid7(),
            name="Wave",
            file_url="https://cdn.example/wave.glb",
            duration_ms=-1,
        )


def test_admin_password_hashing_and_verification() -> None:
    admin = AdminModel.create("root", "StrongPass1")
    assert admin.hashed_password != "StrongPass1"
    assert admin.verify_password("StrongPass1") is True
    assert admin.verify_password("wrong") is False

    with pytest.raises(PasswordValidationError):
        AdminModel.create("other", "weak")


def test_text_validator_optional_empty_slug_and_limits() -> None:
    assert TextValidator.validate_text("name", "", allow_empty=True) == ""
    assert TextValidator.validate_text("name", None, allow_none=True) is None
    assert TextValidator.validate_slug("  hero-1  ") == "hero-1"
    with pytest.raises(TextValidationError):
        TextValidator.validate_slug("Bad Slug")
    with pytest.raises(TextValidationError):
        TextValidator.validate_slug("")
    with pytest.raises(TextValidationError):
        TextValidator.validate_slug("x" * 256)
    assert TextValidator.validate_username(None, allow_none=True) == ""
    assert TextValidator.validate_email(None, allow_none=True) is None
    assert TextValidator.validate_url(None, allow_none=True) is None
    with pytest.raises(TextValidationError):
        TextValidator.validate_email(None)
    with pytest.raises(TextValidationError):
        TextValidator.validate_email("a" * 315 + "@b.com")
    assert TextValidator.validate_url("https://example.com") == "https://example.com"
    with pytest.raises(URLValidationError):
        TextValidator.validate_url("https://example.com/" + "a" * 500)


def test_number_validator_all_bounds() -> None:
    assert NumberValidator.validate_number("x", 5, lt=6) == 5
    assert NumberValidator.validate_number("x", 5, le=5) == 5
    assert NumberValidator.validate_number("x", 5, gt=4) == 5
    assert NumberValidator.validate_number("x", 5, ge=5) == 5
    with pytest.raises(NumberValidationError):
        NumberValidator.validate_number("x", 5, lt=5)
    with pytest.raises(NumberValidationError):
        NumberValidator.validate_number("x", 5, le=4)
    with pytest.raises(NumberValidationError):
        NumberValidator.validate_number("x", 5, gt=5)
    with pytest.raises(NumberValidationError):
        NumberValidator.validate_number("x", 5, ge=6)


@pytest.mark.parametrize(
    "password",
    [
        "short",
        "ALLUPPERCASE1",
        "alllowercase1",
        "NoDigitsHere",
        "A1" + "b" * 127,
    ],
)
def test_auth_validator_rejects_invalid_passwords(password: str) -> None:
    with pytest.raises(PasswordValidationError):
        AuthValidator.validate_password_strength(password)


def test_text_validator_optional_and_error_branches() -> None:
    with pytest.raises(UsernameValidationError, match="cannot be None"):
        TextValidator.validate_username(None)
    with pytest.raises(UsernameValidationError, match="cannot be empty"):
        TextValidator.validate_username("   ")
    with pytest.raises(UsernameValidationError, match="must not exceed"):
        TextValidator.validate_username("a" * 101)

    assert TextValidator.validate_slug(None, allow_none=True) is None
    assert TextValidator.validate_slug("   ", allow_none=True) is None
    with pytest.raises(TextValidationError, match="cannot be None"):
        TextValidator.validate_slug(None)

    with pytest.raises(URLValidationError, match="cannot be None"):
        TextValidator.validate_url(None)
    with pytest.raises(URLValidationError, match="cannot be empty"):
        TextValidator.validate_url("   ")
    assert TextValidator.validate_url("   ", allow_none=True) is None
    with pytest.raises(URLValidationError, match="valid domain"):
        TextValidator.validate_url("https://localhost/model.glb")
