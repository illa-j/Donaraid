from datetime import UTC, datetime
from uuid import UUID, uuid7

from domain.entities import (
    GoogleAccountData,
    TelegramUserData,
    TokenResponse,
    User,
    Wallet,
)
from domain.exceptions import (
    AccountBlockedError,
    ConflictError,
    InvalidRefreshTokenError,
    ValidationError,
)
from domain.security import TokenManager
from domain.services import CrudService
from ports.repositories import (
    UnitOfWorkInterface,
    UserRefreshTokenRepositoryInterface,
    UserRepositoryInterface,
    WalletRepositoryInterface,
)
from ports.services import (
    GoogleAuthVerifierInterface,
    TelegramAuthVerifierInterface,
    UserServiceInterface,
)
from ports.tokens import JwtProviderInterface

_PROFILE_FIELDS = frozenset(
    {"first_name", "last_name", "username", "language_code", "photo_url"}
)


class UserService(CrudService[User], UserServiceInterface):
    repository: UserRepositoryInterface

    def __init__(
        self,
        repository: UserRepositoryInterface,
        wallet_repository: WalletRepositoryInterface,
        refresh_token_repository: UserRefreshTokenRepositoryInterface,
        jwt_provider: JwtProviderInterface,
        telegram_verifier: TelegramAuthVerifierInterface,
        google_verifier: GoogleAuthVerifierInterface,
        uow: UnitOfWorkInterface,
        refresh_token_days: int = 30,
        access_expires_in: int = 0,
        refresh_expires_in: int = 0,
    ) -> None:
        super().__init__(repository, uow)
        self.wallet_repository = wallet_repository
        self.refresh_token_repository = refresh_token_repository
        self.jwt_provider = jwt_provider
        self.telegram_verifier = telegram_verifier
        self.google_verifier = google_verifier
        self.refresh_token_days = refresh_token_days
        self.access_expires_in = access_expires_in
        self.refresh_expires_in = refresh_expires_in

    async def _create_with_wallet(self, user: User) -> User:
        if user.telegram_id is None and user.google_sub is None:
            raise ValidationError("identity", "At least one sign-in method is required")
        if (
            user.telegram_id is not None
            and await self.repository.find_by_telegram_id(user.telegram_id) is not None
        ):
            raise ConflictError("Telegram account is already linked to another user")
        if (
            user.google_sub is not None
            and await self.repository.find_by_google_sub(user.google_sub) is not None
        ):
            raise ConflictError("Google account is already linked to another user")
        created = await self.repository.create(user)
        await self.wallet_repository.create(
            Wallet(id=uuid7(), user_id=created.id, balance=0)
        )
        return created

    async def ensure_bot_user(self, data: TelegramUserData) -> User:
        existing = await self.repository.find_by_telegram_id(data.telegram_id)
        if existing is not None:
            if existing.is_blocked:
                raise AccountBlockedError()
            updates: dict[str, object] = {}
            for field_name in (
                "first_name",
                "username",
                "last_name",
                "language_code",
            ):
                value = getattr(data, field_name)
                if value is not None and getattr(existing, field_name) != value:
                    updates[field_name] = value
            if not updates:
                return existing
            try:
                updated = await self.repository.update(existing, **updates)
                await self.uow.commit()
                return updated
            except Exception:
                await self.uow.rollback()
                raise

        user = User(
            id=uuid7(),
            first_name=data.first_name,
            telegram_id=data.telegram_id,
            username=data.username,
            last_name=data.last_name,
            language_code=data.language_code,
            photo_url=data.photo_url,
        )
        try:
            created = await self._create_with_wallet(user)
            await self.uow.commit()
            return created
        except ConflictError:
            await self.uow.rollback()
            concurrent = await self.repository.find_by_telegram_id(data.telegram_id)
            if concurrent is None:
                raise
            if concurrent.is_blocked:
                raise AccountBlockedError() from None
            return concurrent
        except Exception:
            await self.uow.rollback()
            raise

    async def create(self, user: User) -> User:
        try:
            created = await self._create_with_wallet(user)
            await self.uow.commit()
            return created
        except Exception:
            await self.uow.rollback()
            raise

    def _require_active(self, user: User | None) -> User:
        if user is None:
            raise InvalidRefreshTokenError()
        if user.is_blocked:
            raise AccountBlockedError()
        return user

    async def _issue_tokens(self, user: User) -> TokenResponse:
        token_data = {"sub": str(user.id), "user_id": str(user.id)}
        refresh_token = self.jwt_provider.create_refresh_token(token_data)
        access_token = self.jwt_provider.create_access_token(
            {**token_data, "session": TokenManager.hash_token(refresh_token)}
        )
        await self.refresh_token_repository.save(
            user.id, refresh_token, self.refresh_token_days
        )
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            access_expires_in=self.access_expires_in,
            refresh_expires_in=self.refresh_expires_in,
        )

    async def _register_telegram(self, data: TelegramUserData) -> User:
        user = User(
            id=uuid7(),
            first_name=data.first_name,
            telegram_id=data.telegram_id,
            username=data.username,
            last_name=data.last_name,
            language_code=data.language_code,
            photo_url=data.photo_url,
        )
        return await self._create_with_wallet(user)

    async def _register_google(self, data: GoogleAccountData) -> User:
        first_name = (data.given_name or data.name or "User")[:255]
        user = User(
            id=uuid7(),
            first_name=first_name,
            last_name=data.family_name,
            google_sub=data.sub,
            google_email=data.email,
            photo_url=data.picture,
        )
        return await self._create_with_wallet(user)

    async def login_telegram(self, payload: dict) -> TokenResponse:
        data = await self.telegram_verifier.verify(payload)
        user = await self.repository.find_by_telegram_id(data.telegram_id)
        try:
            if user is None:
                user = await self._register_telegram(data)
            else:
                user = self._require_active(user)
            await self.repository.update_last_active(user.id)
            tokens = await self._issue_tokens(user)
            await self.uow.commit()
            return tokens
        except Exception:
            await self.uow.rollback()
            raise

    async def login_google(self, credential: str) -> TokenResponse:
        data = await self.google_verifier.verify(credential)
        user = await self.repository.find_by_google_sub(data.sub)
        try:
            if user is None:
                user = await self._register_google(data)
            else:
                user = self._require_active(user)
            await self.repository.update_last_active(user.id)
            tokens = await self._issue_tokens(user)
            await self.uow.commit()
            return tokens
        except Exception:
            await self.uow.rollback()
            raise

    async def refresh(self, refresh_token: str) -> TokenResponse:
        payload = self.jwt_provider.decode_refresh_token(refresh_token)
        raw_user_id = payload.get("user_id") or payload.get("sub")
        try:
            user_id = UUID(str(raw_user_id))
        except (TypeError, ValueError) as e:
            raise InvalidRefreshTokenError() from e

        stored = await self.refresh_token_repository.find_by_token(refresh_token)
        if stored is None:
            await self.refresh_token_repository.delete_by_user_id(user_id)
            await self.uow.commit()
            raise InvalidRefreshTokenError("Refresh token has already been used")

        expires_at = stored.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at <= datetime.now(UTC):
            await self.refresh_token_repository.delete_by_token(refresh_token)
            await self.uow.commit()
            raise InvalidRefreshTokenError("Refresh token has expired")

        user = self._require_active(await self.repository.get_by_id(user_id))
        try:
            if not await self.refresh_token_repository.delete_by_token(refresh_token):
                await self.refresh_token_repository.delete_by_user_id(user_id)
                await self.uow.commit()
                raise InvalidRefreshTokenError("Refresh token has already been used")
            tokens = await self._issue_tokens(user)
            await self.uow.commit()
            return tokens
        except InvalidRefreshTokenError:
            raise
        except Exception:
            await self.uow.rollback()
            raise

    async def logout(self, refresh_token: str) -> None:
        try:
            await self.refresh_token_repository.delete_by_token(refresh_token)
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise

    async def update_profile(self, user_id: UUID, **fields: object) -> User:
        unknown = set(fields) - _PROFILE_FIELDS
        if unknown:
            raise ValidationError(
                next(iter(unknown)), "This profile field cannot be updated"
            )
        user = await self.get(user_id)
        if not fields:
            return user
        try:
            updated = await self.repository.update(user, **fields)
            await self.uow.commit()
            return updated
        except Exception:
            await self.uow.rollback()
            raise

    async def link_telegram(self, user_id: UUID, payload: dict) -> User:
        data = await self.telegram_verifier.verify(payload)
        existing = await self.repository.find_by_telegram_id(data.telegram_id)
        if existing is not None and existing.id != user_id:
            raise ConflictError("Telegram account is already linked to another user")
        user = await self.get(user_id)
        fields: dict[str, object] = {"telegram_id": data.telegram_id}
        if data.username:
            fields["username"] = data.username
        if data.photo_url:
            fields["photo_url"] = data.photo_url
        try:
            updated = await self.repository.update(user, **fields)
            await self.uow.commit()
            return updated
        except Exception:
            await self.uow.rollback()
            raise

    async def unlink_telegram(self, user_id: UUID) -> User:
        user = await self.get(user_id)
        if user.google_sub is None:
            raise ValidationError(
                "telegram_id", "At least one sign-in method must remain linked"
            )
        try:
            updated = await self.repository.update(user, telegram_id=None)
            await self.uow.commit()
            return updated
        except Exception:
            await self.uow.rollback()
            raise

    async def link_google(self, user_id: UUID, credential: str) -> User:
        data = await self.google_verifier.verify(credential)
        existing = await self.repository.find_by_google_sub(data.sub)
        if existing is not None and existing.id != user_id:
            raise ConflictError("Google account is already linked to another user")
        user = await self.get(user_id)
        fields: dict[str, object] = {
            "google_sub": data.sub,
            "google_email": data.email,
        }
        if data.picture:
            fields["photo_url"] = data.picture
        try:
            updated = await self.repository.update(user, **fields)
            await self.uow.commit()
            return updated
        except Exception:
            await self.uow.rollback()
            raise

    async def unlink_google(self, user_id: UUID) -> User:
        user = await self.get(user_id)
        if user.telegram_id is None:
            raise ValidationError(
                "google_sub", "At least one sign-in method must remain linked"
            )
        try:
            updated = await self.repository.update(
                user, google_sub=None, google_email=None
            )
            await self.uow.commit()
            return updated
        except Exception:
            await self.uow.rollback()
            raise

    async def set_blocked(self, user_id: UUID, is_blocked: bool) -> User:
        await self.get(user_id)
        try:
            updated = await self.repository.set_blocked(user_id, is_blocked)
            if updated is None:
                raise InvalidRefreshTokenError()
            if is_blocked:
                await self.refresh_token_repository.delete_by_user_id(user_id)
            await self.uow.commit()
            return updated
        except Exception:
            await self.uow.rollback()
            raise
