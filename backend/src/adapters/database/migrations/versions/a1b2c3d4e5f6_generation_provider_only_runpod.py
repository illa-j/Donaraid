"""restrict generation providers to RunPod-backed options

Revision ID: a1b2c3d4e5f6
Revises: f2a3b4c5d6e7
Create Date: 2027-01-01 00:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a1b2c3d4e5f6"
down_revision: str | Sequence[str] | None = "f2a3b4c5d6e7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "UPDATE generations SET provider = NULL WHERE provider = 'hy3d36'"
    )
    op.drop_constraint(
        "ck_generations_provider_valid", "generations", type_="check"
    )
    op.create_check_constraint(
        "ck_generations_provider_valid",
        "generations",
        "provider IS NULL OR provider IN ('hunyuan', 'hymotion')",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_generations_provider_valid", "generations", type_="check"
    )
    op.create_check_constraint(
        "ck_generations_provider_valid",
        "generations",
        "provider IS NULL OR provider IN ('hunyuan', 'hy3d36', 'hymotion')",
    )
