from enum import StrEnum

from sqlalchemy import Enum

from domain.enums import (
    LiveEventStatus,
    LiveEventType,
    LivePlatform,
    StreamStatus,
)


def _values(enum: type[StrEnum]) -> list[str]:
    return [item.value for item in enum]


LIVE_PLATFORM = Enum(
    LivePlatform,
    values_callable=_values,
    name="live_platform",
)
LIVE_EVENT_TYPE = Enum(
    LiveEventType,
    values_callable=_values,
    name="live_event_type",
)
LIVE_EVENT_STATUS = Enum(
    LiveEventStatus,
    values_callable=_values,
    name="live_event_status",
)
STREAM_STATUS = Enum(
    StreamStatus,
    values_callable=_values,
    name="stream_status",
)
