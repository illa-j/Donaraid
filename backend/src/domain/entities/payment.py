import json
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from domain.enums import PaymentStatus


@dataclass
class Payment:
    id: UUID
    user_id: UUID
    credits: int
    stars_amount: int
    payload: str
    status: PaymentStatus = PaymentStatus.PENDING
    telegram_payment_charge_id: str | None = None
    provider_payment_charge_id: str | None = None
    payment_link: str | None = None
    payer_telegram_id: int | None = None
    telegram_bot_id: int | None = None
    completed_at: datetime | None = None
    refunded_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(frozen=True)
class StarsPaymentPayload:
    payment_id: UUID

    def encode(self) -> str:
        return json.dumps({"payment_id": str(self.payment_id)}, separators=(",", ":"))

    @classmethod
    def parse(cls, payload: str) -> StarsPaymentPayload | None:
        try:
            raw = json.loads(payload)["payment_id"]
            return cls(payment_id=UUID(str(raw)))
        except json.JSONDecodeError, KeyError, TypeError, ValueError:
            return None


@dataclass
class StarsInvoice:
    payment_id: UUID
    invoice_link: str
    stars: int
    credits: int


@dataclass
class StarsPaymentResult:
    payload: str
    telegram_payment_charge_id: str
    total_amount: int
    currency: str
    provider_payment_charge_id: str | None = None
    payer_telegram_id: int | None = None
    telegram_bot_id: int | None = None
    refunded: bool = False


@dataclass(frozen=True)
class StarsTransaction:
    id: str
    amount: int
    invoice_payload: str | None = None
    payer_telegram_id: int | None = None


@dataclass
class PaymentCompleted:
    payment_id: UUID
    user_id: UUID
    credits: int
    balance: int
    telegram_id: int | None = None
