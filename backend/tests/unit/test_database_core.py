from dataclasses import dataclass, field
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from sqlalchemy import String, Uuid, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from adapters.database import DatabaseManager
from adapters.database.models import Base, TimestampMixin
from adapters.database.repositories import CrudRepository
from domain.exceptions import DatabaseError


@dataclass
class Item:
    name: str
    id: UUID = field(default_factory=uuid4)


class ItemModel(TimestampMixin, Base):
    __tablename__ = "test_items"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)

    def to_entity(self) -> Item:
        return Item(id=self.id, name=self.name)

    @classmethod
    def from_entity(cls, entity: Item, /) -> ItemModel:
        return cls(id=entity.id, name=entity.name)


class ItemRepository(CrudRepository[ItemModel, Item]):
    model_class = ItemModel
    entity_class = Item


async def test_crud_repository_operations(
    db: DatabaseManager,
) -> None:
    repository = ItemRepository(db)

    created = await repository.create(Item(name="alpha"))
    assert created.id is not None
    assert created.name == "alpha"

    fetched = await repository.get_by_id(created.id)
    assert fetched == created
    assert await repository.count() == 1

    second = await repository.create(Item(name="beta"))
    items = await repository.list()
    assert {item.id for item in items} == {created.id, second.id}

    updated = await repository.update(created, name="renamed")
    assert updated.name == "renamed"
    renamed = await repository.get_by_id(created.id)
    assert renamed is not None
    assert renamed.name == "renamed"

    assert await repository.delete(created.id) is True
    assert await repository.delete(created.id) is False
    assert await repository.get_by_id(created.id) is None


async def test_database_manager_commit_and_rollback(
    db: DatabaseManager,
    db_session: AsyncSession,
) -> None:
    db.add(ItemModel(name="rolled-back"))
    await db.flush()
    await db.rollback()
    assert (
        await db_session.scalar(
            select(ItemModel).where(ItemModel.name == "rolled-back")
        )
        is None
    )

    db.add(ItemModel(name="committed"))
    await db.commit()
    assert (
        await db_session.scalar(select(ItemModel).where(ItemModel.name == "committed"))
        is not None
    )


async def test_crud_repository_raises_database_error(
    db: DatabaseManager,
    db_session: AsyncSession,
) -> None:
    repository = ItemRepository(db)

    with pytest.raises(DatabaseError):
        await repository.update(Item(name="ghost"), name="nope")

    # TimestampMixin provides timezone-aware server-side defaults.
    created = await repository.create(Item(name="stamped"))
    model = await db_session.scalar(select(ItemModel).where(ItemModel.id == created.id))
    assert model is not None
    assert model.created_at.tzinfo is not None
    assert model.updated_at.tzinfo is not None
    assert await db_session.scalar(select(func.count()).select_from(ItemModel)) == 1


async def test_database_manager_wraps_commit_and_rollback_errors() -> None:
    session = AsyncMock()
    session.commit.side_effect = SQLAlchemyError("commit failed")
    session.rollback.side_effect = SQLAlchemyError("rollback failed")
    manager = DatabaseManager(session)
    with pytest.raises(DatabaseError, match="Failed to commit transaction"):
        await manager.commit()
    with pytest.raises(DatabaseError, match="Failed to rollback transaction"):
        await manager.rollback()
