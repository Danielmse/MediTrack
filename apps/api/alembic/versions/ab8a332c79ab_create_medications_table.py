# Copyright 2026 Daniel Maturana — see LICENSE for terms.
"""create medications table

Revision ID: ab8a332c79ab
Revises: ec885a878720
Create Date: 2026-05-29 09:35:41.184639

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ab8a332c79ab'
down_revision: Union[str, Sequence[str], None] = 'ec885a878720'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'medications',
        sa.Column('nplid', sa.String(length=14), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('atc', sa.String(length=8), nullable=False),
        sa.Column('form', sa.String(length=6), nullable=False),
        sa.Column('form_name', sa.String(), nullable=False),
        sa.Column('strength', sa.String(), nullable=True),
        sa.Column('route', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('nplid'),
    )
    op.create_index(op.f('ix_medications_atc'), 'medications', ['atc'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_medications_atc'), table_name='medications')
    op.drop_table('medications')
