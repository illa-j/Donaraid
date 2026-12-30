from enum import StrEnum


class GenerationProvider(StrEnum):
    HUNYUAN = "hunyuan"
    HY3D36 = "hy3d36"
    HYMOTION = "hymotion"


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
