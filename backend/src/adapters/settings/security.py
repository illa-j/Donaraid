from pydantic import Field

from adapters.settings import BaseAppSettings


class SecuritySettings(BaseAppSettings):
    SECURITY_ENABLED: bool = True
    SECURITY_PASSIVE_MODE: bool = False
    SECURITY_REDIS_ENABLED: bool = True
    SECURITY_FAIL_SECURE: bool = True
    SECURITY_REDIS_FAIL_OPEN: bool = False
    SECURITY_TRUSTED_PROXIES: str = ""
    SECURITY_TRUSTED_PROXY_DEPTH: int = Field(default=1, ge=1)
    SECURITY_TRUST_X_FORWARDED_PROTO: bool = False
    SECURITY_RATE_LIMIT: int = Field(default=120, ge=1)
    SECURITY_RATE_LIMIT_WINDOW: int = Field(default=60, ge=1)
    SECURITY_AUTO_BAN_THRESHOLD: int = Field(default=10, ge=1)
    SECURITY_AUTO_BAN_DURATION: int = Field(default=3600, ge=1)
    SECURITY_ENABLE_IP_BANNING: bool = True
    SECURITY_ENABLE_PENETRATION_DETECTION: bool = True
    SECURITY_ENFORCE_HTTPS: bool = False
    SECURITY_HSTS_ENABLED: bool = False
    SECURITY_EXPOSE_DOCS: bool = False
    SECURITY_ALLOWED_HOSTS: str = "localhost,127.0.0.1,testserver,test"
    SECURITY_EXCLUDE_PATHS: str = (
        "/docs,/redoc,/openapi.json,/openapi.yaml,/favicon.ico,/static"
    )

    @staticmethod
    def _csv(value: str) -> list[str]:
        return [item.strip() for item in value.split(",") if item.strip()]

    @property
    def trusted_proxies(self) -> list[str]:
        return self._csv(self.SECURITY_TRUSTED_PROXIES)

    @property
    def allowed_hosts(self) -> list[str]:
        return self._csv(self.SECURITY_ALLOWED_HOSTS)

    @property
    def exclude_paths(self) -> list[str]:
        return self._csv(self.SECURITY_EXCLUDE_PATHS)
