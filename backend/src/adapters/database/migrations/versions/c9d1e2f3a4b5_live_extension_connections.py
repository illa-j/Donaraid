"""add live extension connections

Revision ID: c9d1e2f3a4b5
Revises: b2c3d4e5f6a7
Create Date: 2027-01-02 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c9d1e2f3a4b5"
down_revision: str | Sequence[str] | None = "b2c3d4e5f6a7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "live_extension_connections",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("overlay_id", sa.UUID(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "length(token_hash) = 64",
            name="ck_live_extension_connections_token_hash_length",
        ),
        sa.ForeignKeyConstraint(["overlay_id"], ["overlays.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_live_extension_connections_overlay_id"),
        "live_extension_connections",
        ["overlay_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_live_extension_connections_token_hash"),
        "live_extension_connections",
        ["token_hash"],
        unique=True,
    )
    op.create_index(
        op.f("ix_live_extension_connections_user_id"),
        "live_extension_connections",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_live_extension_connections_user_id"),
        table_name="live_extension_connections",
    )
    op.drop_index(
        op.f("ix_live_extension_connections_token_hash"),
        table_name="live_extension_connections",
    )
    op.drop_index(
        op.f("ix_live_extension_connections_overlay_id"),
        table_name="live_extension_connections",
    )
    op.drop_table("live_extension_connections")
