from abc import ABC, abstractmethod
from uuid import UUID

from domain.entities import GenerationImageInput


class GenerationInputBufferInterface(ABC):
    """Short-lived Redis buffer for normalized generation inputs.

    The input never touches MinIO or the database and is removed immediately
    after the RunPod job has been submitted (or when dispatch gives up).
    """

    @abstractmethod
    async def store(
        self,
        generation_id: UUID,
        payload: GenerationImageInput,
        *,
        ttl_seconds: int,
    ) -> None: ...

    @abstractmethod
    async def load(self, generation_id: UUID) -> GenerationImageInput | None: ...

    @abstractmethod
    async def delete(self, generation_id: UUID) -> None: ...
