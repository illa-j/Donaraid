from enum import StrEnum


class LivePlatform(StrEnum):
    TIKTOK_LIVE = "tiktok_live"
    YOUTUBE = "youtube"


class LiveEventType(StrEnum):
    GIFT = "gift"
    SUBSCRIPTION = "subscription"
    PAID_SUBSCRIPTION = "paid_subscription"


class LiveEventStatus(StrEnum):
    RECEIVED = "received"
    QUEUED = "queued"
    PLAYED = "played"
    IGNORED = "ignored"
    FAILED = "failed"


class StreamStatus(StrEnum):
    SCHEDULED = "scheduled"
    LIVE = "live"
    ENDED = "ended"
    FAILED = "failed"
