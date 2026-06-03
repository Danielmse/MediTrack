# Copyright 2026 Daniel Maturana — see LICENSE for terms.
"""add substances and link medications

Revision ID: b7e2d9c4a1f8
Revises: 3dc7942cae5e
Create Date: 2026-05-31 12:24:51.882051

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7e2d9c4a1f8'
down_revision: Union[str, Sequence[str], None] = '3dc7942cae5e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'substances',
        sa.Column('mpa_id', sa.String(length=16), nullable=False),
        sa.Column('name_sv', sa.String(), nullable=False),
        sa.Column('name_en', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('mpa_id'),
    )
    op.add_column('medications', sa.Column('substance_mpa_id', sa.String(length=16), nullable=True))
    op.create_index(
        op.f('ix_medications_substance_mpa_id'), 'medications', ['substance_mpa_id'], unique=False
    )
    op.create_foreign_key(
        'fk_medications_substance_mpa_id', 'medications', 'substances', ['substance_mpa_id'], ['mpa_id']
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('fk_medications_substance_mpa_id', 'medications', type_='foreignkey')
    op.drop_index(op.f('ix_medications_substance_mpa_id'), table_name='medications')
    op.drop_column('medications', 'substance_mpa_id')
    op.drop_table('substances')
