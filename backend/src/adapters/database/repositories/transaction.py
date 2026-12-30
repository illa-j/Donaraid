from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.models import TransactionModel, WalletModel
from adapters.database.repositories.crud import CrudRepository
from domain.entities import Transaction
from domain.enums import TransactionType
from domain.exceptions import DatabaseError
from ports.repositories import TransactionRepositoryInterface


class TransactionRepository(
    CrudRepository[TransactionModel, Transaction], TransactionRepositoryInterface
):
    model_class = TransactionModel
    entity_class = Transaction

    async def list_by_wallet(
        self,
        wallet_id: UUID,
        skip: int = 0,
        limit: int = 100,
        type: TransactionType | None = None,
    ) -> list[Transaction]:
        try:
            statement = select(TransactionModel).where(
                TransactionModel.wallet_id == wallet_id
            )
            if type is not None:
                statement = statement.where(TransactionModel.type == type)
            statement = (
                statement.order_by(
                    TransactionModel.created_at.desc(),
                    TransactionModel.id.desc(),
                )
                .offset(skip)
                .limit(limit)
            )
            result = await self.db.scalars(statement)
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list wallet transactions", cause=e) from e

    async def list_by_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        type: TransactionType | None = None,
    ) -> list[Transaction]:
        try:
            statement = (
                select(TransactionModel)
                .join(WalletModel, TransactionModel.wallet_id == WalletModel.id)
                .where(WalletModel.user_id == user_id)
            )
            if type is not None:
                statement = statement.where(TransactionModel.type == type)
            statement = (
                statement.order_by(
                    TransactionModel.created_at.desc(),
                    TransactionModel.id.desc(),
                )
                .offset(skip)
                .limit(limit)
            )
            result = await self.db.scalars(statement)
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list user transactions", cause=e) from e

    async def count_by_user(
        self,
        user_id: UUID,
        type: TransactionType | None = None,
    ) -> int:
        try:
            statement = (
                select(func.count())
                .select_from(TransactionModel)
                .join(WalletModel, TransactionModel.wallet_id == WalletModel.id)
                .where(WalletModel.user_id == user_id)
            )
            if type is not None:
                statement = statement.where(TransactionModel.type == type)
            count = await self.db.scalar(statement)
            return int(count or 0)
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to count user transactions", cause=e) from e

    async def list_by_payment(self, payment_id: UUID) -> list[Transaction]:
        try:
            result = await self.db.scalars(
                select(TransactionModel)
                .where(TransactionModel.payment_id == payment_id)
                .order_by(TransactionModel.created_at.asc())
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list payment transactions", cause=e) from e
