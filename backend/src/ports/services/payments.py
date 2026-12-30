from abc import ABC, abstractmethod

from domain.entities import StarsTransaction


class PaymentProviderInterface(ABC):
    @property
    def bot_id(self) -> int | None:
        return None

    @abstractmethod
    async def create_invoice_link(
        self,
        *,
        title: str,
        description: str,
        payload: str,
        stars: int,
    ) -> str: ...

    @abstractmethod
    async def answer_pre_checkout_query(
        self,
        query_id: str,
        *,
        ok: bool,
        error_message: str | None = None,
    ) -> bool: ...

    @abstractmethod
    async def get_star_transactions(
        self, offset: int = 0, limit: int = 100
    ) -> list[StarsTransaction]: ...

    @abstractmethod
    async def close(self) -> None: ...
