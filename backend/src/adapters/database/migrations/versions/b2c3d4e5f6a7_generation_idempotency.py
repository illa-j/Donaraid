"""add generation idempotency key

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2027-01-01 18:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b2c3d4e5f6a7"
down_revision: str | Sequence[str] | None = "a1b2c3d4e5f6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "generations",
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
    )
    op.create_check_constraint(
        "ck_generations_idempotency_key_not_empty",
        "generations",
        "idempotency_key IS NULL OR length(idempotency_key) > 0",
    )
    op.create_unique_constraint(
        "uq_generations_user_idempotency_key",
        "generations",
        ["user_id", "idempotency_key"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_generations_user_idempotency_key", "generations", type_="unique"
    )
    op.drop_constraint(
        "ck_generations_idempotency_key_not_empty",
        "generations",
        type_="check",
    )
    op.drop_column("generations", "idempotency_key")
