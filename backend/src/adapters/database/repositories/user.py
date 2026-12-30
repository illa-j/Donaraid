from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import ColumnElement, select, update
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.models import UserModel
from adapters.database.repositories import CrudRepository
from domain.entities import User
from domain.exceptions import DatabaseError
from ports.repositories import UserRepositoryInterface


class UserRepository(CrudRepository[UserModel, User], UserRepositoryInterface):
    model_class = UserModel
    entity_class = User

    async def find_by_telegram_id(self, telegram_id: int) -> User | None:
        return await self._find_one(
            UserModel.telegram_id == telegram_id,
            "Failed to find user by telegram id",
        )

    async def find_by_google_sub(self, google_sub: str) -> User | None:
        return await self._find_one(
            UserModel.google_sub == google_sub,
            "Failed to find user by google sub",
        )

    async def find_by_google_email(self, google_email: str) -> User | None:
        return await self._find_one(
            UserModel.google_email == google_email,
            "Failed to find user by google email",
        )

    async def find_by_ids(self, user_ids: set[UUID]) -> list[User]:
        if not user_ids:
            return []
        try:
            result = await self.db.scalars(
                select(UserModel).where(UserModel.id.in_(user_ids))
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find users by ids", cause=e) from e

    async def update_last_active(
        self, user_id: UUID, when: datetime | None = None
    ) -> bool:
        try:
            result = await self.db.execute(
                update(UserModel)
                .where(UserModel.id == user_id)
                .values(last_active_at=when or datetime.now(UTC))
                .execution_options(synchronize_session=False)
            )
            await self.db.flush()
            return int(result.rowcount or 0) == 1
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to update user last active", cause=e) from e

    async def set_blocked(self, user_id: UUID, is_blocked: bool) -> User | None:
        try:
            model = await self.db.scalar(
                select(UserModel)
                .where(UserModel.id == user_id)
                .execution_options(populate_existing=True)
            )
            if model is None:
                return None
            model.is_blocked = is_blocked
            await self.db.flush()
            await self.db.refresh(model)
            return model.to_entity()
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to update user blocked state", cause=e) from e

    async def _find_one(
        self, condition: ColumnElement[bool], error_message: str
    ) -> User | None:
        try:
            model = await self.db.scalar(select(UserModel).where(condition))
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError(error_message, cause=e) from e
