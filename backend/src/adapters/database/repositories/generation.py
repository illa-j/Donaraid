from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.models import GenerationModel
from adapters.database.repositories.crud import CrudRepository
from domain.entities import Generation
from domain.enums import GenerationStatus, GenerationType
from domain.exceptions import DatabaseError
from ports.repositories import GenerationRepositoryInterface

_ACTIVE_STATUSES = (
    GenerationStatus.PENDING,
    GenerationStatus.QUEUED,
    GenerationStatus.PROCESSING,
)


class GenerationRepository(
    CrudRepository[GenerationModel, Generation], GenerationRepositoryInterface
):
    model_class = GenerationModel
    entity_class = Generation

    async def find_by_id(
        self, generation_id: UUID, *, for_update: bool = False
    ) -> Generation | None:
        try:
            statement = (
                select(GenerationModel)
                .where(GenerationModel.id == generation_id)
                .execution_options(populate_existing=True)
            )
            if for_update:
                statement = statement.with_for_update()
            model = await self.db.scalar(statement)
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find generation by id", cause=e) from e

    async def find_by_id_for_user(
        self, generation_id: UUID, user_id: UUID
    ) -> Generation | None:
        try:
            model = await self.db.scalar(
                select(GenerationModel).where(
                    GenerationModel.id == generation_id,
                    GenerationModel.user_id == user_id,
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to find user generation", cause=e
            ) from e

    async def find_by_runpod_job_id(
        self, runpod_job_id: str
    ) -> Generation | None:
        try:
            model = await self.db.scalar(
                select(GenerationModel).where(
                    GenerationModel.runpod_job_id == runpod_job_id
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to find generation by RunPod job id", cause=e
            ) from e

    async def list_by_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        type: GenerationType | None = None,
        status: GenerationStatus | None = None,
    ) -> list[Generation]:
        try:
            statement = select(GenerationModel).where(
                GenerationModel.user_id == user_id
            )
            if type is not None:
                statement = statement.where(GenerationModel.type == type)
            if status is not None:
                statement = statement.where(GenerationModel.status == status)
            statement = (
                statement.order_by(GenerationModel.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            result = await self.db.scalars(statement)
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list generations by user", cause=e) from e

    async def count_by_user(self, user_id: UUID) -> int:
        try:
            count = await self.db.scalar(
                select(func.count())
                .select_from(GenerationModel)
                .where(GenerationModel.user_id == user_id)
            )
            return int(count or 0)
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to count user generations", cause=e) from e

    async def list_active(self, limit: int = 500) -> list[Generation]:
        try:
            result = await self.db.scalars(
                select(GenerationModel)
                .where(GenerationModel.status.in_(_ACTIVE_STATUSES))
                .order_by(GenerationModel.created_at.asc(), GenerationModel.id.asc())
                .limit(limit)
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list active generations", cause=e) from e

    async def claim_for_submit(self, generation_id: UUID) -> bool:
        try:
            result = await self.db.execute(
                update(GenerationModel)
                .where(
                    GenerationModel.id == generation_id,
                    GenerationModel.status == GenerationStatus.PENDING,
                )
                .values(status=GenerationStatus.QUEUED)
                .execution_options(synchronize_session=False)
            )
            await self.db.flush()
            return int(result.rowcount or 0) == 1
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to claim generation for submit", cause=e) from e

    async def set_submitted(
        self,
        generation_id: UUID,
        runpod_job_id: str,
        runpod_endpoint_id: str | None = None,
    ) -> bool:
        try:
            fields: dict[str, object] = {"runpod_job_id": runpod_job_id}
            if runpod_endpoint_id is not None:
                fields["runpod_endpoint_id"] = runpod_endpoint_id
            result = await self.db.execute(
                update(GenerationModel)
                .where(
                    GenerationModel.id == generation_id,
                    GenerationModel.status == GenerationStatus.QUEUED,
                    GenerationModel.runpod_job_id.is_(None),
                )
                .values(**fields)
                .execution_options(synchronize_session=False)
            )
            await self.db.flush()
            return int(result.rowcount or 0) == 1
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to mark generation submitted", cause=e) from e

    async def finish(
        self,
        generation_id: UUID,
        status: GenerationStatus,
        *,
        error: str | None = None,
        character_id: UUID | None = None,
        animation_id: UUID | None = None,
        completed_at: datetime | None = None,
    ) -> bool:
        try:
            fields: dict[str, object] = {
                "status": status,
                "error": error,
                "completed_at": completed_at or datetime.now(UTC),
            }
            if character_id is not None:
                fields["character_id"] = character_id
            if animation_id is not None:
                fields["animation_id"] = animation_id
            result = await self.db.execute(
                update(GenerationModel)
                .where(
                    GenerationModel.id == generation_id,
                    GenerationModel.status.in_(_ACTIVE_STATUSES),
                )
                .values(**fields)
                .execution_options(synchronize_session=False)
            )
            await self.db.flush()
            return int(result.rowcount or 0) == 1
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to finish generation", cause=e) from e

    async def cancel_active_for_user(self, user_id: UUID) -> int:
        try:
            result = await self.db.execute(
                update(GenerationModel)
                .where(
                    GenerationModel.user_id == user_id,
                    GenerationModel.status.in_(_ACTIVE_STATUSES),
                )
                .values(
                    status=GenerationStatus.CANCELLED,
                    completed_at=datetime.now(UTC),
                )
                .execution_options(synchronize_session=False)
            )
            await self.db.flush()
            return int(result.rowcount or 0)
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to cancel user generations", cause=e) from e
