from abc import ABC, abstractmethod


class UnitOfWorkInterface(ABC):
    """Explicit transaction boundaries around irreversible external calls."""

    @abstractmethod
    async def commit(self) -> None: ...

    @abstractmethod
    async def rollback(self) -> None: ...
