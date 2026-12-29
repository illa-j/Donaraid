from abc import ABC, abstractmethod

from domain.entities import GoogleAccountData, TelegramUserData


class TelegramAuthVerifierInterface(ABC):
    @abstractmethod
    async def verify(self, payload: dict) -> TelegramUserData: ...


class GoogleAuthVerifierInterface(ABC):
    @abstractmethod
    async def verify(self, credential: str) -> GoogleAccountData: ...
