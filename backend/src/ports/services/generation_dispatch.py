from abc import ABC, abstractmethod
from uuid import UUID


class GenerationDispatchQueueInterface(ABC):
    @abstractmethod
    async def enqueue(self, generation_id: UUID) -> None: ...

    async def aclose(self) -> None:
        return None
