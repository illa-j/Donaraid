import json

import httpx
import pytest

from adapters.payments import TelegramStarsPayments
from domain.exceptions import PaymentProviderError


def _mock_client(handler):
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_create_invoice_link_calls_bot_api() -> None:
    requests: list[tuple[str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(
            (
                request.url.path,
                json.loads(request.content.decode()),
            )
        )
        return httpx.Response(
            200,
            json={"ok": True, "result": "https://t.me/invoice/abc"},
        )

    async with _mock_client(handler) as client:
        provider = TelegramStarsPayments(bot_token="123456:secret", client=client)
        assert provider.bot_id == 123456
        link = await provider.create_invoice_link(
            title="Credits",
            description="100 credits",
            payload='{"payment_id":"p1"}',
            stars=100,
        )
    assert link == "https://t.me/invoice/abc"
    path, payload = requests[0]
    assert path == "/bot123456:secret/createInvoiceLink"
    assert payload["currency"] == "XTR"
    assert payload["prices"] == [{"label": "Credits", "amount": 100}]


async def test_pre_checkout_answer_calls_bot_api() -> None:
    requests: list[tuple[str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(
            (
                request.url.path,
                json.loads(request.content.decode()),
            )
        )
        return httpx.Response(200, json={"ok": True, "result": True})

    async with _mock_client(handler) as client:
        provider = TelegramStarsPayments(bot_token="123456:secret", client=client)
        answered = await provider.answer_pre_checkout_query(
            "q1", ok=False, error_message="Bad amount"
        )

    assert answered is True
    assert requests == [
        (
            "/bot123456:secret/answerPreCheckoutQuery",
            {
                "pre_checkout_query_id": "q1",
                "ok": False,
                "error_message": "Bad amount",
            },
        )
    ]


async def test_unconfigured_provider_raises() -> None:
    provider = TelegramStarsPayments(bot_token="")
    with pytest.raises(PaymentProviderError):
        await provider.create_invoice_link(
            title="Credits",
            description="100 credits",
            payload="payload",
            stars=100,
        )


async def test_provider_error_responses_and_validation() -> None:
    async with _mock_client(
        lambda request: httpx.Response(200, content=b"broken")
    ) as client:
        provider = TelegramStarsPayments(bot_token="123456:secret", client=client)
        with pytest.raises(PaymentProviderError, match="Telegram API request failed"):
            await provider.create_invoice_link(
                title="Credits",
                description="100 credits",
                payload="payload",
                stars=100,
            )

    def failing_request(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    async with _mock_client(failing_request) as client:
        provider = TelegramStarsPayments(bot_token="123456:secret", client=client)
        with pytest.raises(PaymentProviderError):
            await provider.answer_pre_checkout_query("q1", ok=True)

    async with _mock_client(
        lambda request: httpx.Response(400, json={"ok": False, "description": "Bad"})
    ) as client:
        provider = TelegramStarsPayments(bot_token="123456:secret", client=client)
        with pytest.raises(PaymentProviderError, match="Bad"):
            await provider.create_invoice_link(
                title="Credits",
                description="100 credits",
                payload="payload",
                stars=100,
            )

    async with _mock_client(
        lambda request: httpx.Response(500, json={"ok": False})
    ) as client:
        provider = TelegramStarsPayments(bot_token="123456:secret", client=client)
        with pytest.raises(PaymentProviderError, match="Telegram API error"):
            await provider.create_invoice_link(
                title="Credits",
                description="100 credits",
                payload="payload",
                stars=100,
            )

    async with _mock_client(
        lambda request: httpx.Response(200, json={"ok": True, "result": ""})
    ) as client:
        provider = TelegramStarsPayments(bot_token="123456:secret", client=client)
        with pytest.raises(PaymentProviderError, match="no invoice link"):
            await provider.create_invoice_link(
                title="Credits",
                description="100 credits",
                payload="payload",
                stars=100,
            )

    provider = TelegramStarsPayments(bot_token="123456:secret")
    with pytest.raises(PaymentProviderError):
        await provider.create_invoice_link(
            title="Credits",
            description="100 credits",
            payload="payload",
            stars=0,
        )


async def test_pre_checkout_ok_without_error_message() -> None:
    requests: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(json.loads(request.content.decode()))
        return httpx.Response(200, json={"ok": True, "result": True})

    async with _mock_client(handler) as client:
        provider = TelegramStarsPayments(bot_token="123456:secret", client=client)
        assert await provider.answer_pre_checkout_query("q-ok", ok=True) is True

    assert requests == [{"pre_checkout_query_id": "q-ok", "ok": True}]


async def test_provider_close_and_singleton(monkeypatch) -> None:
    import adapters.payments.telegram as telegram_module

    class ClosingClient(httpx.AsyncClient):
        closed: bool = False

        async def aclose(self) -> None:
            self.closed = True

    injected = ClosingClient()
    borrowed = TelegramStarsPayments(bot_token="123456:secret", client=injected)
    await borrowed.close()
    assert injected.closed is False
    assert borrowed._client is None

    owned_client = ClosingClient()
    owned = TelegramStarsPayments(bot_token="123456:secret")
    owned._client = owned_client
    owned._owns_client = True
    await owned.close()
    assert owned_client.closed is True
    assert owned._client is None

    monkeypatch.setattr(telegram_module, "_provider", None)
    first = telegram_module.get_telegram_stars_payments()
    assert telegram_module.get_telegram_stars_payments() is first
    await telegram_module.close_telegram_stars_payments()
    assert telegram_module._provider is None
    assert first._client is None


async def test_get_star_transactions_parses_telegram_payload() -> None:
    requests: list[tuple[str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append((request.url.path, json.loads(request.content.decode())))
        return httpx.Response(
            200,
            json={
                "ok": True,
                "result": {
                    "transactions": [
                        {
                            "id": "charge-1",
                            "amount": 100,
                            "source": {
                                "type": "user",
                                "transaction_type": "invoice_payment",
                                "invoice_payload": '{"payment_id":"p1"}',
                                "user": {
                                    "id": 7777,
                                    "is_bot": False,
                                    "first_name": "A",
                                },
                            },
                        },
                        {
                            "id": "charge-2",
                            "amount": 5,
                            "source": {"type": "fragment"},
                        },
                        {"id": 123, "amount": 10},
                        "not-an-object",
                    ]
                },
            },
        )

    async with _mock_client(handler) as client:
        provider = TelegramStarsPayments(bot_token="123456:secret", client=client)
        transactions = await provider.get_star_transactions(offset=10, limit=5)

    assert requests == [
        (
            "/bot123456:secret/getStarTransactions",
            {"offset": 10, "limit": 5},
        )
    ]
    assert len(transactions) == 2
    assert transactions[0].id == "charge-1"
    assert transactions[0].amount == 100
    assert transactions[0].invoice_payload == '{"payment_id":"p1"}'
    assert transactions[0].payer_telegram_id == 7777
    assert transactions[1].id == "charge-2"
    assert transactions[1].invoice_payload is None
    assert transactions[1].payer_telegram_id is None


async def test_provider_rejects_non_object_response() -> None:
    async with _mock_client(
        lambda request: httpx.Response(200, json=["not", "a", "dict"])
    ) as client:
        provider = TelegramStarsPayments(bot_token="123456:secret", client=client)
        with pytest.raises(PaymentProviderError, match="invalid data"):
            await provider.answer_pre_checkout_query("q1", ok=True)

    async with _mock_client(
        lambda request: httpx.Response(200, json={"ok": True, "result": {}})
    ) as client:
        provider = TelegramStarsPayments(bot_token="123456:secret", client=client)
        with pytest.raises(PaymentProviderError, match="invalid star transactions"):
            await provider.get_star_transactions()
