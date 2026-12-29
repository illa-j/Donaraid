"""link transactions to generations and tune live indexes

Revision ID: 0624dcb7bb18
Revises: 85ab41df8869
Create Date: 2026-12-29 21:23:31.715371

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0624dcb7bb18'
down_revision: Union[str, Sequence[str], None] = '85ab41df8869'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_index(op.f('ix_live_events_trigger_id'), table_name='live_events')
    op.create_index(
        'ix_live_events_trigger_status_occurred',
        'live_events',
        ['trigger_id', 'status', 'occurred_at'],
        unique=False,
    )
    op.drop_constraint(
        'live_triggers_animation_id_fkey', 'live_triggers', type_='foreignkey'
    )
    op.create_foreign_key(
        'live_triggers_animation_id_fkey',
        'live_triggers',
        'animations',
        ['animation_id'],
        ['id'],
        ondelete='CASCADE',
    )
    op.add_column(
        'transactions',
        sa.Column('generation_id', sa.UUID(), nullable=True),
    )
    op.create_index(
        op.f('ix_transactions_generation_id'),
        'transactions',
        ['generation_id'],
        unique=False,
    )
    op.create_index(
        'uq_transactions_payment_top_up',
        'transactions',
        ['payment_id'],
        unique=True,
        postgresql_where=sa.text("type = 'top_up' AND payment_id IS NOT NULL"),
    )
    op.create_foreign_key(
        'fk_transactions_generation_id_generations',
        'transactions',
        'generations',
        ['generation_id'],
        ['id'],
        ondelete='SET NULL',
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        'fk_transactions_generation_id_generations',
        'transactions',
        type_='foreignkey',
    )
    op.drop_index('uq_transactions_payment_top_up', table_name='transactions')
    op.drop_index(op.f('ix_transactions_generation_id'), table_name='transactions')
    op.drop_column('transactions', 'generation_id')
    op.drop_constraint(
        'live_triggers_animation_id_fkey', 'live_triggers', type_='foreignkey'
    )
    op.create_foreign_key(
        'live_triggers_animation_id_fkey',
        'live_triggers',
        'animations',
        ['animation_id'],
        ['id'],
        ondelete='SET NULL',
    )
    op.drop_index(
        'ix_live_events_trigger_status_occurred', table_name='live_events'
    )
    op.create_index(
        op.f('ix_live_events_trigger_id'),
        'live_events',
        ['trigger_id'],
        unique=False,
    )
