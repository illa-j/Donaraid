from functools import lru_cache

from adapters.oauth import GoogleIdTokenVerifier, TelegramAuthVerifier
from adapters.passwords import Argon2PasswordHasher
from adapters.payments import get_telegram_stars_payments
from adapters.tokens import JwtProvider
from ports.security import PasswordHasherInterface
from ports.services import (
    GoogleAuthVerifierInterface,
    PaymentProviderInterface,
    TelegramAuthVerifierInterface,
)
from ports.tokens import JwtProviderInterface


@lru_cache
def get_password_hasher() -> PasswordHasherInterface:
    return Argon2PasswordHasher()


@lru_cache
def get_jwt_provider() -> JwtProviderInterface:
    return JwtProvider()


@lru_cache
def get_telegram_verifier() -> TelegramAuthVerifierInterface:
    return TelegramAuthVerifier()


@lru_cache
def get_google_verifier() -> GoogleAuthVerifierInterface:
    return GoogleIdTokenVerifier()


def get_payment_provider() -> PaymentProviderInterface:
    return get_telegram_stars_payments()
