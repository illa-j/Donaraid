from abc import ABC, abstractmethod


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
    async def close(self) -> None: ...
