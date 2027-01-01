from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class NormalizedImage:
    data: bytes
    content_type: str
    width: int
    height: int
    sha256: str


class GenerationImageProcessorInterface(ABC):
    @abstractmethod
    async def normalize(
        self, data: bytes, *, content_type: str | None = None
    ) -> NormalizedImage: ...
