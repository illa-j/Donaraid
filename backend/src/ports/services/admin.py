from abc import abstractmethod
from uuid import UUID

from domain.entities import Admin, TokenResponse
from ports.services.crud import CrudServiceInterface


class AdminServiceInterface(CrudServiceInterface[Admin]):
    @abstractmethod
    async def create_admin(
        self, username: str, raw_password: str, is_owner: bool = False
    ) -> Admin: ...

    @abstractmethod
    async def update_admin(
        self,
        admin_id: UUID,
        *,
        username: str | None = None,
        raw_password: str | None = None,
        is_owner: bool | None = None,
    ) -> Admin: ...

    @abstractmethod
    async def login(self, username: str, password: str) -> TokenResponse: ...

    @abstractmethod
    async def refresh(self, refresh_token: str) -> TokenResponse: ...

    @abstractmethod
    async def logout(self, refresh_token: str) -> bool: ...

    @abstractmethod
    async def change_password(
        self,
        admin_id: UUID,
        current_password: str,
        new_password: str,
    ) -> None: ...
