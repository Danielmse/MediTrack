# Copyright 2026 Daniel Maturana — see LICENSE for terms.
"""add documents and medication links

Revision ID: c3f8a1d29e64
Revises: b7e2d9c4a1f8
Create Date: 2026-05-31 13:19:02.512903

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c3f8a1d29e64'
down_revision: Union[str, Sequence[str], None] = 'b7e2d9c4a1f8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'documents',
        sa.Column('id', sa.String(length=32), nullable=False),
        sa.Column('typ', sa.String(length=8), nullable=False),
        sa.Column('language', sa.String(), nullable=False),
        sa.Column('version_date', sa.Date(), nullable=True),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('source_url', sa.String(), nullable=False),
        sa.Column('sha256', sa.String(length=64), nullable=True),
        sa.Column('object_key', sa.String(), nullable=True),
        sa.Column('text', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_table(
        'medication_documents',
        sa.Column('nplid', sa.String(length=14), nullable=False),
        sa.Column('document_id', sa.String(length=32), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id']),
        sa.ForeignKeyConstraint(['nplid'], ['medications.nplid']),
        sa.PrimaryKeyConstraint('nplid', 'document_id'),
    )
    op.create_index(
        op.f('ix_medication_documents_document_id'),
        'medication_documents', ['document_id'], unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_medication_documents_document_id'), table_name='medication_documents')
    op.drop_table('medication_documents')
    op.drop_table('documents')
