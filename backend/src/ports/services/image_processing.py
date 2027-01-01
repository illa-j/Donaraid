from abc import ABC, abstractmethod

from domain.entities import NormalizedImage


class GenerationImageProcessorInterface(ABC):
    @abstractmethod
    async def normalize(
        self, data: bytes, *, content_type: str | None = None
    ) -> NormalizedImage: ...
