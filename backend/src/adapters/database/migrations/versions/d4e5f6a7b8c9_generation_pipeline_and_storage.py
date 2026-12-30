"""generation pipeline and storage metadata

Revision ID: d4e5f6a7b8c9
Revises: b7c2e4f1a9d3
Create Date: 2026-12-30 22:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, Sequence[str], None] = "b7c2e4f1a9d3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("generations", sa.Column("provider", sa.String(32), nullable=True))
    op.add_column("generations", sa.Column("stage", sa.String(64), nullable=True))
    op.add_column("generations", sa.Column("progress", sa.Integer(), nullable=True))
    op.add_column(
        "generations", sa.Column("duration_seconds", sa.Integer(), nullable=True)
    )
    op.add_column("generations", sa.Column("duration_ms", sa.Integer(), nullable=True))
    op.add_column(
        "generations", sa.Column("clip_name", sa.String(100), nullable=True)
    )
    op.add_column("generations", sa.Column("is_loop", sa.Boolean(), nullable=True))
    op.add_column(
        "generations",
        sa.Column("result", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.create_check_constraint(
        "ck_generations_provider_valid",
        "generations",
        "provider IS NULL OR provider IN ('hunyuan', 'hy3d36', 'hymotion')",
    )
    op.create_check_constraint(
        "ck_generations_progress_range",
        "generations",
        "progress IS NULL OR (progress >= 0 AND progress <= 100)",
    )
    op.create_check_constraint(
        "ck_generations_duration_seconds_positive",
        "generations",
        "duration_seconds IS NULL OR duration_seconds > 0",
    )
    op.create_check_constraint(
        "ck_generations_duration_ms_non_negative",
        "generations",
        "duration_ms IS NULL OR duration_ms >= 0",
    )
    op.create_check_constraint(
        "ck_generations_clip_name_not_empty",
        "generations",
        "clip_name IS NULL OR length(clip_name) > 0",
    )
    op.create_index(
        "ix_generations_status_created",
        "generations",
        ["status", "created_at"],
        unique=False,
    )

    op.add_column(
        "characters", sa.Column("rig_fbx_url", sa.String(1024), nullable=True)
    )
    op.add_column(
        "characters", sa.Column("rigged_model_url", sa.String(1024), nullable=True)
    )
    op.add_column(
        "characters",
        sa.Column(
            "is_rigged",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.add_column(
        "characters",
        sa.Column("asset_meta", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.create_check_constraint(
        "ck_characters_rig_fbx_url_not_empty",
        "characters",
        "rig_fbx_url IS NULL OR length(rig_fbx_url) > 0",
    )
    op.create_check_constraint(
        "ck_characters_rigged_model_url_not_empty",
        "characters",
        "rigged_model_url IS NULL OR length(rigged_model_url) > 0",
    )

    op.add_column(
        "animations", sa.Column("clip_name", sa.String(100), nullable=True)
    )
    op.add_column(
        "animations",
        sa.Column(
            "is_loop",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.add_column(
        "animations",
        sa.Column("asset_meta", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.create_check_constraint(
        "ck_animations_clip_name_not_empty",
        "animations",
        "clip_name IS NULL OR length(clip_name) > 0",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_animations_clip_name_not_empty", "animations", type_="check"
    )
    op.drop_column("animations", "asset_meta")
    op.drop_column("animations", "is_loop")
    op.drop_column("animations", "clip_name")

    op.drop_constraint(
        "ck_characters_rigged_model_url_not_empty", "characters", type_="check"
    )
    op.drop_constraint(
        "ck_characters_rig_fbx_url_not_empty", "characters", type_="check"
    )
    op.drop_column("characters", "asset_meta")
    op.drop_column("characters", "is_rigged")
    op.drop_column("characters", "rigged_model_url")
    op.drop_column("characters", "rig_fbx_url")

    op.drop_index("ix_generations_status_created", table_name="generations")
    op.drop_constraint(
        "ck_generations_clip_name_not_empty", "generations", type_="check"
    )
    op.drop_constraint(
        "ck_generations_duration_ms_non_negative", "generations", type_="check"
    )
    op.drop_constraint(
        "ck_generations_duration_seconds_positive", "generations", type_="check"
    )
    op.drop_constraint("ck_generations_progress_range", "generations", type_="check")
    op.drop_constraint("ck_generations_provider_valid", "generations", type_="check")
    op.drop_column("generations", "result")
    op.drop_column("generations", "is_loop")
    op.drop_column("generations", "clip_name")
    op.drop_column("generations", "duration_ms")
    op.drop_column("generations", "duration_seconds")
    op.drop_column("generations", "progress")
    op.drop_column("generations", "stage")
    op.drop_column("generations", "provider")
