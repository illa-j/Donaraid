from sqlalchemy import func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from adapters.database.types import TIMESTAMPTZ


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[TIMESTAMPTZ] = mapped_column(
        server_default=func.now(),
    )
    updated_at: Mapped[TIMESTAMPTZ] = mapped_column(
        server_default=func.now(),
        onupdate=func.now(),
    )
