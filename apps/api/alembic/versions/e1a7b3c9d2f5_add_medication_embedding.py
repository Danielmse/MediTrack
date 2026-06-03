# Copyright 2026 Daniel Maturana — see LICENSE for terms.
"""add medication embedding

Revision ID: e1a7b3c9d2f5
Revises: c3f8a1d29e64
Create Date: 2026-05-31 15:16:33.417688

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import pgvector.sqlalchemy


# revision identifiers, used by Alembic.
revision: str = 'e1a7b3c9d2f5'
down_revision: Union[str, Sequence[str], None] = 'c3f8a1d29e64'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # pgvector is enabled by the initial migration; one 1024-dim vector per medication.
    op.add_column('medications', sa.Column('embedding', pgvector.sqlalchemy.Vector(dim=1024), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('medications', 'embedding')
