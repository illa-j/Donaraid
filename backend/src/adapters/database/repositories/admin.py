from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.models import AdminModel
from adapters.database.repositories.crud import CrudRepository
from domain.entities import Admin
from domain.exceptions import DatabaseError
from ports.repositories import AdminRepositoryInterface


class AdminRepository(CrudRepository[AdminModel, Admin], AdminRepositoryInterface):
    model_class = AdminModel
    entity_class = Admin

    async def find_by_username(self, username: str) -> Admin | None:
        try:
            model = await self.db.scalar(
                select(AdminModel).where(AdminModel.username == username)
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find admin by username", cause=e) from e
