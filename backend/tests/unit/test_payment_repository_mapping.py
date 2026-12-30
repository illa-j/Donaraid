from typing import cast
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid7

import pytest
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from adapters.database import DatabaseManager
from adapters.database.repositories import PaymentRepository
from domain.entities import Payment
from domain.exceptions import DatabaseError, PendingInvoiceExistsError


def _payment() -> Payment:
    return Payment(
        id=uuid7(),
        user_id=uuid7(),
        credits=10,
        stars_amount=10,
        payload=f"payload-{uuid7()}",
    )


async def test_payment_repository_maps_unique_violation_to_domain_error() -> None:
    db = MagicMock()
    orig = Exception("unique")
    orig.sqlstate = "23505"  # type: ignore[attr-defined]
    db.flush = AsyncMock(side_effect=IntegrityError("INSERT INTO payments", {}, orig))
    repository = PaymentRepository(cast(DatabaseManager, db))
    with pytest.raises(PendingInvoiceExistsError) as exc_info:
        await repository.create(_payment())
    assert isinstance(exc_info.value.__cause__, DatabaseError)


async def test_payment_repository_preserves_other_database_errors() -> None:
    db = MagicMock()
    db.flush = AsyncMock(side_effect=SQLAlchemyError("boom"))
    repository = PaymentRepository(cast(DatabaseManager, db))
    with pytest.raises(DatabaseError):
        await repository.create(_payment())


async def test_payment_reconcile_offset_persists_between_reads(db) -> None:
    repository = PaymentRepository(db)
    assert await repository.get_reconcile_offset() == 0
    await repository.set_reconcile_offset(42)
    await db.commit()
    assert await repository.get_reconcile_offset() == 42
    await repository.set_reconcile_offset(7)
    await db.commit()
    assert await repository.get_reconcile_offset() == 7
    with pytest.raises(ValueError, match="negative"):
        await repository.set_reconcile_offset(-1)
