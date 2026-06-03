# Copyright 2026 Daniel Maturana — see LICENSE for terms.
"""add medication embedding hnsw index

Revision ID: a8c1f3e7b2d4
Revises: e1a7b3c9d2f5
Create Date: 2026-05-31 17:19:08.451802

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'a8c1f3e7b2d4'
down_revision: Union[str, Sequence[str], None] = 'e1a7b3c9d2f5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # HNSW index for fast approximate cosine search over the medication embeddings.
    op.create_index(
        'ix_medications_embedding',
        'medications',
        ['embedding'],
        postgresql_using='hnsw',
        postgresql_ops={'embedding': 'vector_cosine_ops'},
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_medications_embedding', table_name='medications')
