from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.database_manager import DatabaseManager
from adapters.database.models import AdminRefreshTokenModel
from domain.entities import AdminRefreshToken
from domain.exceptions import DatabaseError
from domain.security import TokenManager
from ports.repositories import AdminRefreshTokenRepositoryInterface


class AdminRefreshTokenRepository(AdminRefreshTokenRepositoryInterface):
    model_class = AdminRefreshTokenModel

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    async def save(
        self, admin_id: UUID, token: str, days_valid: int
    ) -> AdminRefreshToken:
        try:
            model = self.model_class.create(
                admin_id=admin_id,
                days_valid=days_valid,
                token=token,
            )
            self.db.add(model)
            await self.db.flush()
            return model.to_entity()
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to save admin refresh token", cause=e) from e

    async def find_by_token(self, token: str) -> AdminRefreshToken | None:
        try:
            hashed = TokenManager.hash_token(token)
            model = await self.db.scalar(
                select(self.model_class).where(
                    self.model_class.hashed_token == hashed
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find admin refresh token", cause=e) from e

    async def delete_by_token(self, token: str) -> bool:
        try:
            hashed = TokenManager.hash_token(token)
            result = await self.db.execute(
                delete(self.model_class)
                .where(self.model_class.hashed_token == hashed)
                .execution_options(synchronize_session=False)
            )
            await self.db.flush()
            return int(result.rowcount or 0) == 1
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to delete admin refresh token", cause=e) from e

    async def delete_by_admin_id(self, admin_id: UUID) -> bool:
        try:
            result = await self.db.execute(
                delete(self.model_class)
                .where(self.model_class.admin_id == admin_id)
                .execution_options(synchronize_session=False)
            )
            await self.db.flush()
            return int(result.rowcount or 0) > 0
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to delete admin refresh tokens by admin id", cause=e
            ) from e
