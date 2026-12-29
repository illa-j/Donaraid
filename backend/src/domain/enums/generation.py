from enum import StrEnum


class GenerationType(StrEnum):
    CHARACTER = "character"
    ANIMATION = "animation"


class GenerationStatus(StrEnum):
    PENDING = "pending"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"
