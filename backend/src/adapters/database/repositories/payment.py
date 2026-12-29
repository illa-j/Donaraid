from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.models import PaymentModel
from adapters.database.repositories.crud import CrudRepository
from domain.entities import Payment
from domain.enums import PaymentStatus
from domain.exceptions import DatabaseError
from ports.repositories import PaymentRepositoryInterface


class PaymentRepository(
    CrudRepository[PaymentModel, Payment], PaymentRepositoryInterface
):
    model_class = PaymentModel
    entity_class = Payment

    async def find_by_payload(self, payload: str) -> Payment | None:
        try:
            model = await self.db.scalar(
                select(PaymentModel).where(PaymentModel.payload == payload)
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find payment by payload", cause=e) from e

    async def find_by_telegram_charge_id(self, charge_id: str) -> Payment | None:
        try:
            model = await self.db.scalar(
                select(PaymentModel).where(
                    PaymentModel.telegram_payment_charge_id == charge_id
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to find payment by Telegram charge id", cause=e
            ) from e

    async def find_pending_by_user(self, user_id: UUID) -> Payment | None:
        try:
            model = await self.db.scalar(
                select(PaymentModel)
                .where(
                    PaymentModel.user_id == user_id,
                    PaymentModel.status == PaymentStatus.PENDING,
                )
                .order_by(PaymentModel.created_at.desc())
                .limit(1)
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find pending payment", cause=e) from e

    async def list_by_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        status: PaymentStatus | None = None,
    ) -> list[Payment]:
        try:
            statement = select(PaymentModel).where(PaymentModel.user_id == user_id)
            if status is not None:
                statement = statement.where(PaymentModel.status == status)
            statement = (
                statement.order_by(PaymentModel.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            result = await self.db.scalars(statement)
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list payments by user", cause=e) from e

    async def transition_status(
        self,
        payment_id: UUID,
        *,
        allowed_from: tuple[PaymentStatus, ...],
        to_status: PaymentStatus,
        **fields: object,
    ) -> bool:
        try:
            result = await self.db.execute(
                update(PaymentModel)
                .where(
                    PaymentModel.id == payment_id,
                    PaymentModel.status.in_(allowed_from),
                )
                .values(status=to_status, **fields)
                .execution_options(synchronize_session=False)
            )
            await self.db.flush()
            return int(result.rowcount or 0) == 1
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to transition payment status", cause=e
            ) from e

    async def mark_completed(
        self,
        payment_id: UUID,
        *,
        telegram_payment_charge_id: str,
        provider_payment_charge_id: str | None = None,
        completed_at: datetime | None = None,
    ) -> bool:
        fields: dict[str, object] = {
            "telegram_payment_charge_id": telegram_payment_charge_id,
            "completed_at": completed_at or datetime.now(UTC),
        }
        if provider_payment_charge_id is not None:
            fields["provider_payment_charge_id"] = provider_payment_charge_id
        return await self.transition_status(
            payment_id,
            allowed_from=(PaymentStatus.PENDING,),
            to_status=PaymentStatus.COMPLETED,
            **fields,
        )

    async def mark_refunded(
        self, payment_id: UUID, *, refunded_at: datetime | None = None
    ) -> bool:
        return await self.transition_status(
            payment_id,
            allowed_from=(PaymentStatus.COMPLETED,),
            to_status=PaymentStatus.REFUNDED,
            refunded_at=refunded_at or datetime.now(UTC),
        )

    async def cancel_pending(self, payment_id: UUID) -> bool:
        return await self.transition_status(
            payment_id,
            allowed_from=(PaymentStatus.PENDING,),
            to_status=PaymentStatus.CANCELLED,
        )
