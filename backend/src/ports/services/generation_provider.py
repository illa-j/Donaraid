from abc import ABC, abstractmethod

from domain.entities import ProviderJobStatus


class GenerationProviderInterface(ABC):
    @abstractmethod
    async def submit(self, task: str, payload: dict[str, object]) -> str: ...

    @abstractmethod
    async def status(self, job_id: str) -> ProviderJobStatus: ...

    async def aclose(self) -> None:
        return None
