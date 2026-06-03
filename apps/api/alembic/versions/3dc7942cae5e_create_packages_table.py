# Copyright 2026 Daniel Maturana — see LICENSE for terms.
"""create packages table

Revision ID: 3dc7942cae5e
Revises: ab8a332c79ab
Create Date: 2026-05-30 09:39:02.617004

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3dc7942cae5e'
down_revision: Union[str, Sequence[str], None] = 'ab8a332c79ab'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'packages',
        sa.Column('nplpackid', sa.String(length=14), nullable=False),
        sa.Column('nplid', sa.String(length=14), nullable=False),
        sa.Column('pack_text', sa.String(), nullable=False),
        sa.Column('withdrawal_date', sa.Date(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['nplid'], ['medications.nplid']),
        sa.PrimaryKeyConstraint('nplpackid'),
    )
    op.create_index(op.f('ix_packages_nplid'), 'packages', ['nplid'], unique=False)
    op.create_index(op.f('ix_packages_withdrawal_date'), 'packages', ['withdrawal_date'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_packages_withdrawal_date'), table_name='packages')
    op.drop_index(op.f('ix_packages_nplid'), table_name='packages')
    op.drop_table('packages')
