from enum import StrEnum


class LivePlatform(StrEnum):
    TIKTOK_LIVE = "tiktok_live"
    YOUTUBE = "youtube"


class LiveEventType(StrEnum):
    GIFT = "gift"
    FOLLOW = "follow"
    PAID_FOLLOW = "paid_follow"


class LiveEventStatus(StrEnum):
    RECEIVED = "received"
    QUEUED = "queued"
    IGNORED = "ignored"
    FAILED = "failed"


class OverlayActionStatus(StrEnum):
    QUEUED = "queued"
    PLAYED = "played"
    EXPIRED = "expired"
    FAILED = "failed"
