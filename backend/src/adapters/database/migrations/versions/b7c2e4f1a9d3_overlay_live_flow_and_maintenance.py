"""overlay-centric live flow, action queue and maintenance indexes

Revision ID: b7c2e4f1a9d3
Revises: 9f3c1a7b2e10
Create Date: 2026-12-30 18:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7c2e4f1a9d3'
down_revision: Union[str, Sequence[str], None] = '9f3c1a7b2e10'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # --- Overlay channel binding + ingest token fields ---------------------
    op.add_column('overlays', sa.Column('channel_id', sa.UUID(), nullable=True))
    op.add_column(
        'overlays',
        sa.Column('ingest_token_hash', sa.String(length=64), nullable=True),
    )
    op.add_column(
        'overlays',
        sa.Column(
            'ingest_token_created_at',
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )
    op.add_column(
        'overlays',
        sa.Column(
            'ingest_token_last_used_at',
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )
    op.execute(
        """
        UPDATE overlays o
        SET channel_id = latest.channel_id
        FROM (
            SELECT DISTINCT ON (overlay_id)
                   overlay_id, channel_id
            FROM stream_sessions
            ORDER BY overlay_id, created_at DESC, id DESC
        ) latest
        WHERE o.id = latest.overlay_id
        """
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM overlays WHERE channel_id IS NULL) THEN
                RAISE EXCEPTION
                    'Cannot bind channel_id for all overlays; assign a live channel to every overlay before migrating';
            END IF;
        END
        $$;
        """
    )
    op.alter_column('overlays', 'channel_id', nullable=False)
    op.create_foreign_key(
        'overlays_channel_id_fkey',
        'overlays',
        'live_channels',
        ['channel_id'],
        ['id'],
        ondelete='CASCADE',
    )
    op.create_index(
        op.f('ix_overlays_channel_id'), 'overlays', ['channel_id'], unique=False
    )
    op.create_index(
        op.f('ix_overlays_ingest_token_hash'),
        'overlays',
        ['ingest_token_hash'],
        unique=True,
    )

    # --- Live trigger TTL replaces cooldown --------------------------------
    op.drop_constraint(
        'uq_live_triggers_character_event', 'live_triggers', type_='unique'
    )
    op.add_column(
        'live_triggers',
        sa.Column(
            'queue_ttl_seconds',
            sa.Integer(),
            server_default=sa.text('60'),
            nullable=False,
        ),
    )
    op.execute(
        "UPDATE live_triggers SET event_key = lower(btrim(event_key))"
    )
    op.drop_constraint(
        'ck_live_triggers_cooldown_non_negative',
        'live_triggers',
        type_='check',
    )
    op.drop_column('live_triggers', 'cooldown_seconds')
    op.create_check_constraint(
        'ck_live_triggers_queue_ttl_non_negative',
        'live_triggers',
        'queue_ttl_seconds >= 0',
    )

    # --- Live events move from session_id to overlay_id --------------------
    op.add_column('live_events', sa.Column('overlay_id', sa.UUID(), nullable=True))
    op.execute(
        """
        UPDATE live_events e
        SET overlay_id = s.overlay_id
        FROM stream_sessions s
        WHERE e.session_id = s.id
        """
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM live_events WHERE overlay_id IS NULL) THEN
                RAISE EXCEPTION
                    'Cannot bind overlay_id for all live_events before removing stream_sessions';
            END IF;
        END
        $$;
        """
    )
    op.alter_column('live_events', 'overlay_id', nullable=False)
    op.drop_constraint(
        'uq_live_events_session_external', 'live_events', type_='unique'
    )
    op.drop_constraint(
        'live_events_session_id_fkey', 'live_events', type_='foreignkey'
    )
    op.drop_constraint(
        'live_events_trigger_id_fkey', 'live_events', type_='foreignkey'
    )
    op.drop_index('ix_live_events_session_occurred', table_name='live_events')
    op.drop_index(op.f('ix_live_events_session_id'), table_name='live_events')
    op.drop_index(
        'ix_live_events_trigger_status_occurred', table_name='live_events'
    )
    op.drop_column('live_events', 'session_id')
    op.drop_column('live_events', 'trigger_id')
    op.create_foreign_key(
        'live_events_overlay_id_fkey',
        'live_events',
        'overlays',
        ['overlay_id'],
        ['id'],
        ondelete='CASCADE',
    )
    op.create_index(
        op.f('ix_live_events_overlay_id'), 'live_events', ['overlay_id'], unique=False
    )
    op.create_unique_constraint(
        'uq_live_events_overlay_external',
        'live_events',
        ['overlay_id', 'external_event_id'],
    )
    op.create_index(
        'ix_live_events_overlay_occurred',
        'live_events',
        ['overlay_id', 'occurred_at'],
        unique=False,
    )
    op.create_index(
        'ix_live_events_occurred_at', 'live_events', ['occurred_at'], unique=False
    )

    # --- Enum value changes ------------------------------------------------
    op.execute("ALTER TABLE live_events ALTER COLUMN status DROP DEFAULT")
    op.execute(
        "CREATE TYPE live_event_type_new AS ENUM ('gift', 'follow', 'paid_follow')"
    )
    op.execute(
        """
        ALTER TABLE live_triggers
        ALTER COLUMN event_type TYPE live_event_type_new
        USING (
            CASE event_type::text
                WHEN 'subscription' THEN 'follow'
                WHEN 'paid_subscription' THEN 'paid_follow'
                ELSE event_type::text
            END
        )::live_event_type_new
        """
    )
    op.execute(
        """
        ALTER TABLE live_events
        ALTER COLUMN event_type TYPE live_event_type_new
        USING (
            CASE event_type::text
                WHEN 'subscription' THEN 'follow'
                WHEN 'paid_subscription' THEN 'paid_follow'
                ELSE event_type::text
            END
        )::live_event_type_new
        """
    )
    op.execute("DROP TYPE live_event_type")
    op.execute("ALTER TYPE live_event_type_new RENAME TO live_event_type")

    op.execute(
        "CREATE TYPE live_event_status_new AS ENUM ('received', 'queued', 'ignored', 'failed')"
    )
    op.execute(
        """
        ALTER TABLE live_events
        ALTER COLUMN status TYPE live_event_status_new
        USING (
            CASE status::text
                WHEN 'played' THEN 'ignored'
                ELSE status::text
            END
        )::live_event_status_new
        """
    )
    op.execute("DROP TYPE live_event_status")
    op.execute("ALTER TYPE live_event_status_new RENAME TO live_event_status")
    op.execute(
        "ALTER TABLE live_events ALTER COLUMN status SET DEFAULT 'received'::live_event_status"
    )

    op.create_check_constraint(
        'ck_live_events_amount_currency_pair',
        'live_events',
        '(amount IS NULL) = (currency IS NULL)',
    )

    # --- Overlay action queue ---------------------------------------------
    op.create_table(
        'overlay_actions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('overlay_id', sa.UUID(), nullable=False),
        sa.Column('event_id', sa.UUID(), nullable=True),
        sa.Column('trigger_id', sa.UUID(), nullable=True),
        sa.Column('animation_id', sa.UUID(), nullable=True),
        sa.Column('line', sa.String(length=500), nullable=True),
        sa.Column(
            'priority', sa.Integer(), server_default=sa.text('0'), nullable=False
        ),
        sa.Column(
            'status',
            sa.Enum(
                'queued',
                'played',
                'expired',
                'failed',
                name='overlay_action_status',
            ),
            server_default='queued',
            nullable=False,
        ),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('delivered_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('played_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.Column(
            'updated_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.CheckConstraint(
            'expires_at IS NULL OR expires_at > created_at',
            name='ck_overlay_actions_expires_after_created',
        ),
        sa.ForeignKeyConstraint(
            ['animation_id'], ['animations.id'], ondelete='SET NULL'
        ),
        sa.ForeignKeyConstraint(
            ['event_id'], ['live_events.id'], ondelete='SET NULL'
        ),
        sa.ForeignKeyConstraint(
            ['overlay_id'], ['overlays.id'], ondelete='CASCADE'
        ),
        sa.ForeignKeyConstraint(
            ['trigger_id'], ['live_triggers.id'], ondelete='SET NULL'
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_overlay_actions_overlay_id'),
        'overlay_actions',
        ['overlay_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_overlay_actions_event_id'),
        'overlay_actions',
        ['event_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_overlay_actions_trigger_id'),
        'overlay_actions',
        ['trigger_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_overlay_actions_animation_id'),
        'overlay_actions',
        ['animation_id'],
        unique=False,
    )
    op.create_index(
        'ix_overlay_actions_queue',
        'overlay_actions',
        ['overlay_id', 'status', 'priority', 'created_at'],
        unique=False,
    )
    op.create_index(
        'ix_overlay_actions_status_expires',
        'overlay_actions',
        ['status', 'expires_at'],
        unique=False,
    )

    # --- Drop legacy stream sessions --------------------------------------
    op.drop_index('ix_stream_sessions_user_status', table_name='stream_sessions')
    op.drop_index(op.f('ix_stream_sessions_user_id'), table_name='stream_sessions')
    op.drop_index(
        op.f('ix_stream_sessions_overlay_id'), table_name='stream_sessions'
    )
    op.drop_index(
        op.f('ix_stream_sessions_character_id'), table_name='stream_sessions'
    )
    op.drop_index(
        op.f('ix_stream_sessions_channel_id'), table_name='stream_sessions'
    )
    op.drop_table('stream_sessions')
    op.execute("DROP TYPE IF EXISTS stream_status")

    # --- Maintenance indexes ----------------------------------------------
    op.create_index(
        op.f('ix_user_refresh_tokens_expires_at'),
        'user_refresh_tokens',
        ['expires_at'],
        unique=False,
    )
    op.create_index(
        op.f('ix_admin_refresh_tokens_expires_at'),
        'admin_refresh_tokens',
        ['expires_at'],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(
        op.f('ix_admin_refresh_tokens_expires_at'),
        table_name='admin_refresh_tokens',
    )
    op.drop_index(
        op.f('ix_user_refresh_tokens_expires_at'),
        table_name='user_refresh_tokens',
    )

    op.execute(
        "CREATE TYPE stream_status AS ENUM ('scheduled', 'live', 'ended', 'failed')"
    )
    op.create_table(
        'stream_sessions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('channel_id', sa.UUID(), nullable=False),
        sa.Column('overlay_id', sa.UUID(), nullable=False),
        sa.Column('character_id', sa.UUID(), nullable=False),
        sa.Column(
            'platform',
            sa.Enum('tiktok_live', 'youtube', name='live_platform'),
            nullable=False,
        ),
        sa.Column('external_stream_id', sa.String(length=255), nullable=True),
        sa.Column('title', sa.String(length=255), nullable=True),
        sa.Column(
            'status',
            sa.Enum(
                'scheduled',
                'live',
                'ended',
                'failed',
                name='stream_status',
            ),
            server_default='scheduled',
            nullable=False,
        ),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.Column(
            'updated_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.CheckConstraint(
            'ended_at IS NULL OR started_at IS NULL OR ended_at >= started_at',
            name='ck_stream_sessions_ended_after_started',
        ),
        sa.ForeignKeyConstraint(['channel_id'], ['live_channels.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['character_id'], ['characters.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['overlay_id'], ['overlays.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_stream_sessions_channel_id'),
        'stream_sessions',
        ['channel_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_stream_sessions_character_id'),
        'stream_sessions',
        ['character_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_stream_sessions_overlay_id'),
        'stream_sessions',
        ['overlay_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_stream_sessions_user_id'),
        'stream_sessions',
        ['user_id'],
        unique=False,
    )
    op.create_index(
        'ix_stream_sessions_user_status',
        'stream_sessions',
        ['user_id', 'status'],
        unique=False,
    )

    op.drop_table('overlay_actions')
    op.execute("DROP TYPE IF EXISTS overlay_action_status")

    # Revert enums back to legacy values.
    op.execute("ALTER TABLE live_events ALTER COLUMN status DROP DEFAULT")
    op.execute(
        "CREATE TYPE live_event_status_old AS ENUM ('received', 'queued', 'played', 'ignored', 'failed')"
    )
    op.execute(
        """
        ALTER TABLE live_events
        ALTER COLUMN status TYPE live_event_status_old
        USING status::text::live_event_status_old
        """
    )
    op.execute("DROP TYPE live_event_status")
    op.execute("ALTER TYPE live_event_status_old RENAME TO live_event_status")
    op.execute(
        "ALTER TABLE live_events ALTER COLUMN status SET DEFAULT 'received'::live_event_status"
    )

    op.execute(
        "CREATE TYPE live_event_type_old AS ENUM ('gift', 'subscription', 'paid_subscription')"
    )
    op.execute(
        """
        ALTER TABLE live_triggers
        ALTER COLUMN event_type TYPE live_event_type_old
        USING (
            CASE event_type::text
                WHEN 'follow' THEN 'subscription'
                WHEN 'paid_follow' THEN 'paid_subscription'
                ELSE event_type::text
            END
        )::live_event_type_old
        """
    )
    op.execute(
        """
        ALTER TABLE live_events
        ALTER COLUMN event_type TYPE live_event_type_old
        USING (
            CASE event_type::text
                WHEN 'follow' THEN 'subscription'
                WHEN 'paid_follow' THEN 'paid_subscription'
                ELSE event_type::text
            END
        )::live_event_type_old
        """
    )
    op.execute("DROP TYPE live_event_type")
    op.execute("ALTER TYPE live_event_type_old RENAME TO live_event_type")

    op.add_column(
        'live_events',
        sa.Column('trigger_id', sa.UUID(), nullable=True),
    )
    op.add_column(
        'live_events',
        sa.Column('session_id', sa.UUID(), nullable=True),
    )
    op.create_foreign_key(
        'live_events_trigger_id_fkey',
        'live_events',
        'live_triggers',
        ['trigger_id'],
        ['id'],
        ondelete='SET NULL',
    )
    op.create_index(
        'ix_live_events_trigger_status_occurred',
        'live_events',
        ['trigger_id', 'status', 'occurred_at'],
        unique=False,
    )

    op.drop_constraint(
        'ck_live_events_amount_currency_pair', 'live_events', type_='check'
    )
    op.drop_index(op.f('ix_live_events_overlay_id'), table_name='live_events')
    op.drop_index('ix_live_events_overlay_occurred', table_name='live_events')
    op.drop_index('ix_live_events_occurred_at', table_name='live_events')
    op.drop_constraint(
        'uq_live_events_overlay_external', 'live_events', type_='unique'
    )
    op.drop_constraint(
        'live_events_overlay_id_fkey', 'live_events', type_='foreignkey'
    )
    op.drop_column('live_events', 'overlay_id')
    op.alter_column('live_events', 'session_id', nullable=False)
    op.create_foreign_key(
        'live_events_session_id_fkey',
        'live_events',
        'stream_sessions',
        ['session_id'],
        ['id'],
        ondelete='CASCADE',
    )
    op.create_index(
        op.f('ix_live_events_session_id'), 'live_events', ['session_id'], unique=False
    )
    op.create_index(
        'ix_live_events_session_occurred',
        'live_events',
        ['session_id', 'occurred_at'],
        unique=False,
    )
    op.create_unique_constraint(
        'uq_live_events_session_external',
        'live_events',
        ['session_id', 'external_event_id'],
    )

    op.add_column(
        'live_triggers',
        sa.Column(
            'cooldown_seconds', sa.Integer(), server_default=sa.text('0'), nullable=False
        ),
    )
    op.drop_constraint(
        'ck_live_triggers_queue_ttl_non_negative',
        'live_triggers',
        type_='check',
    )
    op.drop_column('live_triggers', 'queue_ttl_seconds')
    op.create_check_constraint(
        'ck_live_triggers_cooldown_non_negative',
        'live_triggers',
        'cooldown_seconds >= 0',
    )
    op.create_unique_constraint(
        'uq_live_triggers_character_event',
        'live_triggers',
        ['character_id', 'platform', 'event_type', 'event_key'],
    )

    op.drop_index(op.f('ix_overlays_ingest_token_hash'), table_name='overlays')
    op.drop_index(op.f('ix_overlays_channel_id'), table_name='overlays')
    op.drop_constraint('overlays_channel_id_fkey', 'overlays', type_='foreignkey')
    op.drop_column('overlays', 'ingest_token_last_used_at')
    op.drop_column('overlays', 'ingest_token_created_at')
    op.drop_column('overlays', 'ingest_token_hash')
    op.drop_column('overlays', 'channel_id')
