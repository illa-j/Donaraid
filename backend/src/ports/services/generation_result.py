from abc import ABC, abstractmethod
from uuid import UUID


class GenerationResultSignerInterface(ABC):
    @abstractmethod
    def create_token(self, generation_id: UUID) -> str: ...

    @abstractmethod
    def verify_token(self, token: str, generation_id: UUID) -> bool: ...
