from typing import Literal

from pydantic import Field, model_validator

from adapters.settings.base import BaseAppSettings


class CookieSettings(BaseAppSettings):
    COOKIE_SECURE: bool = Field(default=True)
    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = Field(default="lax")
    COOKIE_DOMAIN: str | None = None
    FRONTEND_ORIGINS: str = "http://localhost:3000"
    FRONTEND_AUTH_SUCCESS_URL: str = "http://localhost:3000/"

    @property
    def frontend_origins(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.FRONTEND_ORIGINS.split(",")
            if origin.strip()
        ]

    @model_validator(mode="after")
    def validate_samesite(self) -> "CookieSettings":
        if self.COOKIE_SAMESITE == "none" and not self.COOKIE_SECURE:
            raise ValueError("SameSite=None cookies require COOKIE_SECURE=true")
        return self
