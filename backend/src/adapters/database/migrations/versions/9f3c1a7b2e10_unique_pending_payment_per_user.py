"""ensure only one pending payment per user

Revision ID: 9f3c1a7b2e10
Revises: 0624dcb7bb18
Create Date: 2026-12-30 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9f3c1a7b2e10'
down_revision: Union[str, Sequence[str], None] = '0624dcb7bb18'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Keep the newest pending invoice per user and cancel older duplicates
    # before enforcing the partial unique index.
    op.execute(
        """
        WITH ranked AS (
            SELECT id,
                   row_number() OVER (
                       PARTITION BY user_id
                       ORDER BY created_at DESC, id DESC
                   ) AS rn
            FROM payments
            WHERE status = 'pending'
        )
        UPDATE payments p
        SET status = 'cancelled', updated_at = now()
        FROM ranked r
        WHERE p.id = r.id AND r.rn > 1
        """
    )
    op.create_index(
        'uq_payments_pending_per_user',
        'payments',
        ['user_id'],
        unique=True,
        postgresql_where=sa.text("status = 'pending'"),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('uq_payments_pending_per_user', table_name='payments')
