from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException

from adapters.api.dependencies import get_payment_provider, get_payment_service
from adapters.api.routes.crud import domain_error_to_http
from adapters.settings import settings
from domain.entities import StarsPaymentResult
from domain.exceptions import DomainError
from ports.services import (
    PaymentProviderInterface,
    PaymentServiceInterface,
)

router = APIRouter(prefix="/payments/telegram", tags=["payments"])


@router.post("/webhook")
async def telegram_webhook(
    update: dict[str, Any],
    service: Annotated[
        PaymentServiceInterface, Depends(get_payment_service)
    ],
    provider: Annotated[
        PaymentProviderInterface, Depends(get_payment_provider)
    ],
    secret_token: Annotated[
        str | None,
        Header(alias="X-Telegram-Bot-Api-Secret-Token"),
    ] = None,
) -> dict[str, bool]:
    configured = settings.TELEGRAM_SETTINGS.TELEGRAM_WEBHOOK_SECRET
    if configured and secret_token != configured:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")

    try:
        pre_checkout = update.get("pre_checkout_query")
        if isinstance(pre_checkout, dict):
            sender = pre_checkout.get("from") or {}
            error = await service.validate_pre_checkout(
                str(pre_checkout.get("invoice_payload") or ""),
                int(pre_checkout.get("total_amount") or 0),
                str(pre_checkout.get("currency") or ""),
                payer_telegram_id=sender.get("id"),
                telegram_bot_id=provider.bot_id,
            )
            await provider.answer_pre_checkout_query(
                str(pre_checkout.get("id") or ""),
                ok=error is None,
                error_message=error,
            )
            return {"ok": True}

        message = update.get("message")
        if isinstance(message, dict):
            sender = message.get("from") or {}
            payer_id = sender.get("id")
            successful = message.get("successful_payment")
            if isinstance(successful, dict):
                await service.handle_successful_payment(
                    StarsPaymentResult(
                        payload=str(
                            successful.get("invoice_payload") or ""
                        ),
                        telegram_payment_charge_id=str(
                            successful.get(
                                "telegram_payment_charge_id"
                            )
                            or ""
                        ),
                        provider_payment_charge_id=successful.get(
                            "provider_payment_charge_id"
                        ),
                        total_amount=int(
                            successful.get("total_amount") or 0
                        ),
                        currency=str(successful.get("currency") or ""),
                        payer_telegram_id=payer_id,
                        telegram_bot_id=provider.bot_id,
                    )
                )
                return {"ok": True}
        return {"ok": True}
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
