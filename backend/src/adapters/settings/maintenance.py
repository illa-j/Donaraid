from pydantic import Field

from adapters.settings import BaseAppSettings


class MaintenanceSettings(BaseAppSettings):
    CLEANUP_BATCH_SIZE: int = Field(default=1000, ge=1, le=10_000)
    LIVE_EVENT_RETENTION_DAYS: int = Field(default=7, ge=1, le=365)
    OVERLAY_ACTION_RETENTION_HOURS: int = Field(default=24, ge=1, le=8760)
    PAYMENT_RETRY_BATCH_SIZE: int = Field(default=100, ge=1, le=500)
    PAYMENT_RECONCILE_LIMIT: int = Field(default=100, ge=1, le=100)
    OVERLAY_WS_POLL_INTERVAL_SECONDS: float = Field(default=5.0, ge=1.0, le=60.0)
