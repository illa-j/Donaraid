from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from adapters.database.models import PaymentModel, PaymentSyncStateModel
from adapters.database.repositories import CrudRepository
from adapters.database.repositories.errors import is_unique_violation
from domain.entities import Payment
from domain.enums import PaymentStatus
from domain.exceptions import (
    DatabaseError,
    PendingInvoiceExistsError,
)
from ports.repositories import PaymentRepositoryInterface

_RECONCILE_PROVIDER = "telegram_stars"


class PaymentRepository(
    CrudRepository[PaymentModel, Payment], PaymentRepositoryInterface
):
    model_class = PaymentModel
    entity_class = Payment

    async def create(self, instance: Payment) -> Payment:
        try:
            return await super().create(instance)
        except DatabaseError as exc:
            if isinstance(exc.cause, IntegrityError) and is_unique_violation(exc.cause):
                raise PendingInvoiceExistsError() from exc
            raise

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
            raise DatabaseError("Failed to transition payment status", cause=e) from e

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

    async def cancel_pending(self, payment_id: UUID) -> bool:
        return await self.transition_status(
            payment_id,
            allowed_from=(PaymentStatus.PENDING,),
            to_status=PaymentStatus.CANCELLED,
        )

    async def mark_failed(self, payment_id: UUID) -> bool:
        return await self.transition_status(
            payment_id,
            allowed_from=(PaymentStatus.PENDING,),
            to_status=PaymentStatus.FAILED,
        )

    async def attach_invoice_link(self, payment_id: UUID, payment_link: str) -> bool:
        try:
            result = await self.db.execute(
                update(PaymentModel)
                .where(
                    PaymentModel.id == payment_id,
                    PaymentModel.status == PaymentStatus.PENDING,
                    PaymentModel.payment_link.is_(None),
                )
                .values(payment_link=payment_link)
                .execution_options(synchronize_session=False)
            )
            await self.db.flush()
            return int(result.rowcount or 0) == 1
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to attach payment link", cause=e) from e

    async def list_stale_pending_invoices(
        self, created_before: datetime, limit: int = 100
    ) -> list[Payment]:
        try:
            result = await self.db.scalars(
                select(PaymentModel)
                .where(
                    PaymentModel.status == PaymentStatus.PENDING,
                    PaymentModel.payment_link.is_(None),
                    PaymentModel.created_at < created_before,
                )
                .order_by(PaymentModel.created_at.asc())
                .limit(limit)
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list stale pending payments", cause=e) from e

    async def get_reconcile_offset(self) -> int:
        try:
            offset = await self.db.scalar(
                select(PaymentSyncStateModel.next_offset).where(
                    PaymentSyncStateModel.provider == _RECONCILE_PROVIDER
                )
            )
            return int(offset or 0)
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to get payment reconcile offset", cause=e
            ) from e

    async def set_reconcile_offset(self, offset: int) -> None:
        if offset < 0:
            raise ValueError("Reconcile offset cannot be negative")
        try:
            model = await self.db.get(PaymentSyncStateModel, _RECONCILE_PROVIDER)
            if model is None:
                self.db.add(
                    PaymentSyncStateModel(
                        provider=_RECONCILE_PROVIDER,
                        next_offset=offset,
                    )
                )
            else:
                model.next_offset = offset
            await self.db.flush()
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to save payment reconcile offset", cause=e
            ) from e
