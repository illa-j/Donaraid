import hmac
from typing import Annotated

from fastapi import Header, HTTPException, status

from adapters.settings import settings


def verify_runpod_webhook_secret(
    secret: Annotated[str | None, Header(alias="X-RunPod-Secret")] = None,
) -> None:
    expected = settings.GENERATION_SETTINGS.RUNPOD_WEBHOOK_SECRET
    if not expected or secret is None or not hmac.compare_digest(secret, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook secret",
        )
