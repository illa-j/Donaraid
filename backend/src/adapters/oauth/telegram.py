import hashlib
import hmac
import re
import time
from urllib.parse import quote, urlencode

from adapters.settings import settings
from domain.entities import TelegramUserData
from domain.exceptions import TelegramAuthError
from ports.services import TelegramAuthVerifierInterface

MAX_AGE_SECONDS = 3600
FUTURE_SKEW_SECONDS = 60
TELEGRAM_OAUTH_URL = "https://oauth.telegram.org/auth"


class TelegramOAuthClient:
    def __init__(
        self,
        *,
        bot_token: str | None = None,
        redirect_uri: str | None = None,
        origin: str | None = None,
    ) -> None:
        telegram = settings.TELEGRAM_SETTINGS
        token = (
            bot_token
            if bot_token is not None
            else telegram.TELEGRAM_BOT_TOKEN
        ).strip()
        prefix = token.split(":", 1)[0]
        self._bot_id = int(prefix) if prefix.isdigit() else None
        self._redirect_uri = (
            redirect_uri
            if redirect_uri is not None
            else telegram.TELEGRAM_OAUTH_REDIRECT_URI
        )
        self._origin = (
            origin if origin is not None else telegram.TELEGRAM_OAUTH_ORIGIN
        )

    @property
    def configured(self) -> bool:
        return self._bot_id is not None

    def authorization_url(self, state: str) -> str:
        if self._bot_id is None:
            raise TelegramAuthError("Telegram OAuth is not configured")
        separator = "&" if "?" in self._redirect_uri else "?"
        return_to = (
            f"{self._redirect_uri}{separator}state={quote(state)}"
        )
        params = {
            "bot_id": self._bot_id,
            "origin": self._origin,
            "return_to": return_to,
        }
        return f"{TELEGRAM_OAUTH_URL}?{urlencode(params)}"


class TelegramAuthVerifier(TelegramAuthVerifierInterface):
    def __init__(self, bot_token: str | None = None) -> None:
        token = (
            bot_token
            if bot_token is not None
            else settings.TELEGRAM_SETTINGS.TELEGRAM_BOT_TOKEN
        )
        self._bot_token = token.strip()

    async def verify(self, payload: dict) -> TelegramUserData:
        if not self._bot_token:
            raise TelegramAuthError("Telegram login is not configured")

        received_hash = payload.get("hash")
        if not received_hash or not isinstance(received_hash, str):
            raise TelegramAuthError("Missing Telegram hash")
        if not re.fullmatch(r"[0-9a-f]{64}", received_hash):
            raise TelegramAuthError("Invalid Telegram hash")

        fields = {
            key: str(value)
            for key, value in payload.items()
            if key != "hash" and value is not None
        }
        check_string = "\n".join(
            f"{key}={fields[key]}" for key in sorted(fields)
        )
        secret_key = hashlib.sha256(self._bot_token.encode()).digest()
        expected = hmac.new(
            secret_key, check_string.encode(), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(expected, received_hash):
            raise TelegramAuthError("Invalid Telegram hash")

        try:
            auth_date = int(payload.get("auth_date", 0))
        except (TypeError, ValueError) as e:
            raise TelegramAuthError("Invalid Telegram auth_date") from e
        now = time.time()
        if now - auth_date > MAX_AGE_SECONDS or auth_date - now > FUTURE_SKEW_SECONDS:
            raise TelegramAuthError("Telegram auth data is outdated")

        try:
            telegram_id = int(payload["id"])
        except (KeyError, TypeError, ValueError) as e:
            raise TelegramAuthError("Invalid Telegram ID") from e

        first_name = payload.get("first_name")
        if not first_name or not isinstance(first_name, str):
            raise TelegramAuthError("Missing Telegram first name")

        return TelegramUserData(
            telegram_id=telegram_id,
            first_name=first_name,
            username=payload.get("username"),
            last_name=payload.get("last_name"),
            language_code=payload.get("language_code"),
            photo_url=payload.get("photo_url"),
        )
