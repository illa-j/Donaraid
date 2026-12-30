from abc import abstractmethod
from uuid import UUID

from domain.entities import TelegramUserData, TokenResponse, User
from ports.services import CrudServiceInterface


class UserServiceInterface(CrudServiceInterface[User]):
    @abstractmethod
    async def ensure_bot_user(self, data: TelegramUserData) -> User: ...

    @abstractmethod
    async def login_telegram(self, payload: dict) -> TokenResponse: ...

    @abstractmethod
    async def login_google(self, credential: str) -> TokenResponse: ...

    @abstractmethod
    async def refresh(self, refresh_token: str) -> TokenResponse: ...

    @abstractmethod
    async def logout(self, refresh_token: str) -> None: ...

    @abstractmethod
    async def update_profile(self, user_id: UUID, **fields: object) -> User: ...

    @abstractmethod
    async def link_telegram(self, user_id: UUID, payload: dict) -> User: ...

    @abstractmethod
    async def unlink_telegram(self, user_id: UUID) -> User: ...

    @abstractmethod
    async def link_google(self, user_id: UUID, credential: str) -> User: ...

    @abstractmethod
    async def unlink_google(self, user_id: UUID) -> User: ...

    @abstractmethod
    async def set_blocked(self, user_id: UUID, is_blocked: bool) -> User: ...
