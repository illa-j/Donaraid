from datetime import UTC, datetime
from uuid import UUID, uuid7

from domain.entities import Admin, TokenResponse
from domain.exceptions import (
    ConflictError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
)
from domain.security import TokenManager
from domain.services.crud import CrudService
from domain.validators import AuthValidator, TextValidator
from ports.repositories import (
    AdminRefreshTokenRepositoryInterface,
    AdminRepositoryInterface,
    UnitOfWorkInterface,
)
from ports.security import PasswordHasherInterface
from ports.services import AdminServiceInterface
from ports.tokens import JwtProviderInterface


class AdminService(CrudService[Admin], AdminServiceInterface):
    repository: AdminRepositoryInterface

    def __init__(
        self,
        repository: AdminRepositoryInterface,
        refresh_token_repository: AdminRefreshTokenRepositoryInterface,
        jwt_provider: JwtProviderInterface,
        password_hasher: PasswordHasherInterface,
        uow: UnitOfWorkInterface,
        refresh_token_days: int = 30,
        access_expires_in: int = 0,
        refresh_expires_in: int = 0,
    ) -> None:
        super().__init__(repository, uow)
        self.refresh_token_repository = refresh_token_repository
        self.jwt_provider = jwt_provider
        self.password_hasher = password_hasher
        self.refresh_token_days = refresh_token_days
        self.access_expires_in = access_expires_in
        self.refresh_expires_in = refresh_expires_in

    async def create_admin(
        self, username: str, raw_password: str, is_owner: bool = False
    ) -> Admin:
        normalized = TextValidator.validate_username(
            username, field_username="Username"
        )
        AuthValidator.validate_password_strength(raw_password)
        if await self.repository.find_by_username(normalized) is not None:
            raise ConflictError("Admin with this username already exists")
        admin = Admin(
            id=uuid7(),
            username=normalized,
            hashed_password=self.password_hasher.hash_password(raw_password),
            is_owner=is_owner,
        )
        return await super().create(admin)

    async def update_admin(
        self,
        admin_id: UUID,
        *,
        username: str | None = None,
        raw_password: str | None = None,
        is_owner: bool | None = None,
    ) -> Admin:
        admin = await self.get(admin_id)
        fields: dict[str, object] = {}
        revoke_tokens = False
        if username is not None:
            normalized = TextValidator.validate_username(
                username, field_username="Username"
            )
            existing = await self.repository.find_by_username(normalized)
            if existing is not None and existing.id != admin_id:
                raise ConflictError("Admin with this username already exists")
            fields["username"] = normalized
        if raw_password is not None:
            AuthValidator.validate_password_strength(raw_password)
            fields["hashed_password"] = self.password_hasher.hash_password(
                raw_password
            )
            revoke_tokens = True
        if is_owner is not None:
            fields["is_owner"] = is_owner

        if not fields:
            return admin

        try:
            updated = await self.repository.update(admin, **fields)
            if revoke_tokens:
                await self.refresh_token_repository.delete_by_admin_id(admin_id)
            await self.uow.commit()
            return updated
        except Exception:
            await self.uow.rollback()
            raise

    async def _issue_tokens(self, admin: Admin) -> TokenResponse:
        if admin.id is None:
            raise InvalidCredentialsError()
        token_data = {
            "sub": str(admin.id),
            "admin_id": str(admin.id),
            "username": admin.username,
        }
        refresh_token = self.jwt_provider.create_refresh_token(token_data)
        access_token = self.jwt_provider.create_access_token(
            {**token_data, "session": TokenManager.hash_token(refresh_token)}
        )
        await self.refresh_token_repository.save(
            admin.id, refresh_token, self.refresh_token_days
        )
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            access_expires_in=self.access_expires_in,
            refresh_expires_in=self.refresh_expires_in,
        )

    async def login(self, username: str, password: str) -> TokenResponse:
        admin = await self.repository.find_by_username(username)
        if (
            admin is None
            or not admin.hashed_password
            or not self.password_hasher.verify_password(
                password, admin.hashed_password
            )
        ):
            raise InvalidCredentialsError()

        try:
            if self.password_hasher.needs_rehash(admin.hashed_password):
                admin = await self.repository.update(
                    admin,
                    hashed_password=self.password_hasher.hash_password(password),
                )
            tokens = await self._issue_tokens(admin)
            await self.uow.commit()
            return tokens
        except Exception:
            await self.uow.rollback()
            raise

    async def refresh(self, refresh_token: str) -> TokenResponse:
        payload = self.jwt_provider.decode_refresh_token(refresh_token)
        raw_admin_id = payload.get("admin_id") or payload.get("sub")
        try:
            admin_id = UUID(str(raw_admin_id))
        except (TypeError, ValueError) as e:
            raise InvalidRefreshTokenError() from e

        stored = await self.refresh_token_repository.find_by_token(refresh_token)
        if stored is None:
            await self.refresh_token_repository.delete_by_admin_id(admin_id)
            await self.uow.commit()
            raise InvalidRefreshTokenError("Refresh token has already been used")

        expires_at = stored.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at <= datetime.now(UTC):
            await self.refresh_token_repository.delete_by_token(refresh_token)
            await self.uow.commit()
            raise InvalidRefreshTokenError("Refresh token has expired")

        admin = await self.repository.get_by_id(admin_id)
        if admin is None or admin.id is None:
            raise InvalidRefreshTokenError()

        try:
            if not await self.refresh_token_repository.delete_by_token(
                refresh_token
            ):
                await self.refresh_token_repository.delete_by_admin_id(admin_id)
                await self.uow.commit()
                raise InvalidRefreshTokenError(
                    "Refresh token has already been used"
                )
            tokens = await self._issue_tokens(admin)
            await self.uow.commit()
            return tokens
        except InvalidRefreshTokenError:
            raise
        except Exception:
            await self.uow.rollback()
            raise

    async def logout(self, refresh_token: str) -> bool:
        try:
            deleted = await self.refresh_token_repository.delete_by_token(
                refresh_token
            )
            await self.uow.commit()
            return deleted
        except Exception:
            await self.uow.rollback()
            raise

    async def change_password(
        self,
        admin_id: UUID,
        current_password: str,
        new_password: str,
    ) -> None:
        admin = await self.get(admin_id)
        if (
            not admin.hashed_password
            or not self.password_hasher.verify_password(
                current_password, admin.hashed_password
            )
        ):
            raise InvalidCredentialsError("Current password is incorrect")
        AuthValidator.validate_password_strength(new_password)
        try:
            await self.repository.update(
                admin,
                hashed_password=self.password_hasher.hash_password(new_password),
            )
            await self.refresh_token_repository.delete_by_admin_id(admin_id)
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise
