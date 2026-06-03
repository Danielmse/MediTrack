# Copyright 2026 Daniel Maturana — see LICENSE for terms.
"""add stock cards and stock transactions

Revision ID: b6d4f2a8c3e1
Revises: e4a8d2c6f1b3
Create Date: 2026-06-02 10:07:22.614839

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = 'b6d4f2a8c3e1'
down_revision: Union[str, Sequence[str], None] = 'e4a8d2c6f1b3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # stock_cards: current snapshot per ward × package (composite PK, no surrogate).
    op.create_table(
        'stock_cards',
        sa.Column('ward_id', sa.Integer, sa.ForeignKey('wards.id'), primary_key=True),
        sa.Column('nplpackid', sa.String(14), sa.ForeignKey('packages.nplpackid'),
                  primary_key=True),
        sa.Column('quantity_on_hand', sa.Integer, nullable=False, server_default='0'),
        sa.Column('par_level', sa.Integer, nullable=True),
        sa.Column('max_level', sa.Integer, nullable=True),
        sa.Column('last_counted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # stock_transactions: immutable movement log; running sum = on_hand.
    op.create_table(
        'stock_transactions',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('ward_id', sa.Integer, sa.ForeignKey('wards.id'),
                  nullable=False, index=True),
        sa.Column('nplpackid', sa.String(14), sa.ForeignKey('packages.nplpackid'),
                  nullable=False, index=True),
        sa.Column('type', sa.String(16), nullable=False),
        sa.Column('quantity', sa.Integer, nullable=False),
        sa.Column('order_id', sa.Integer, sa.ForeignKey('orders.id'),
                  nullable=True, index=True),
        sa.Column('reference', sa.String(60), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.func.now(), index=True),
    )


def downgrade() -> None:
    op.drop_table('stock_transactions')
    op.drop_table('stock_cards')
