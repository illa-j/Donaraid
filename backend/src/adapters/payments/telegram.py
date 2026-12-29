from typing import Any

import httpx

from adapters.settings import settings
from domain.exceptions import PaymentProviderError
from ports.services import PaymentProviderInterface

STARS_CURRENCY = "XTR"
TELEGRAM_API_BASE = "https://api.telegram.org"


class TelegramStarsPayments(PaymentProviderInterface):
    def __init__(
        self,
        bot_token: str | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        token = (
            bot_token
            if bot_token is not None
            else settings.TELEGRAM_SETTINGS.TELEGRAM_BOT_TOKEN
        )
        self._token = token.strip()
        self._client = client
        self._owns_client = client is None

    @property
    def configured(self) -> bool:
        return bool(self._token)

    @property
    def bot_id(self) -> int | None:
        prefix = self._token.split(":", 1)[0]
        return int(prefix) if prefix.isdigit() else None

    def _client_instance(self) -> httpx.AsyncClient:
        if not self._token:
            raise PaymentProviderError("Telegram bot token is not configured")
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=15.0)
        return self._client

    async def _call(
        self, method: str, payload: dict[str, Any]
    ) -> Any:
        client = self._client_instance()
        url = f"{TELEGRAM_API_BASE}/bot{self._token}/{method}"
        try:
            response = await client.post(url, json=payload)
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise PaymentProviderError(
                f"Telegram API request failed: {method}"
            ) from exc
        if not response.is_success or not data.get("ok"):
            description = data.get("description") if isinstance(data, dict) else None
            raise PaymentProviderError(
                description or f"Telegram API error: {method}"
            )
        return data.get("result")

    async def create_invoice_link(
        self,
        *,
        title: str,
        description: str,
        payload: str,
        stars: int,
    ) -> str:
        if stars < 1:
            raise PaymentProviderError("Telegram Stars amount must be at least 1")
        result = await self._call(
            "createInvoiceLink",
            {
                "title": title,
                "description": description,
                "payload": payload,
                "currency": STARS_CURRENCY,
                "prices": [{"label": title, "amount": stars}],
            },
        )
        if not isinstance(result, str) or not result:
            raise PaymentProviderError("Telegram returned no invoice link")
        return result

    async def answer_pre_checkout_query(
        self,
        query_id: str,
        *,
        ok: bool,
        error_message: str | None = None,
    ) -> bool:
        payload: dict[str, Any] = {
            "pre_checkout_query_id": query_id,
            "ok": ok,
        }
        if error_message:
            payload["error_message"] = error_message
        await self._call("answerPreCheckoutQuery", payload)
        return True

    async def close(self) -> None:
        if self._client is not None and self._owns_client:
            await self._client.aclose()
        self._client = None


_provider: TelegramStarsPayments | None = None


def get_telegram_stars_payments() -> TelegramStarsPayments:
    global _provider
    if _provider is None:
        _provider = TelegramStarsPayments()
    return _provider


async def close_telegram_stars_payments() -> None:
    global _provider
    if _provider is not None:
        await _provider.close()
        _provider = None
