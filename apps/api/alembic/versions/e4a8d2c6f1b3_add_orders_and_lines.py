# Copyright 2026 Daniel Maturana — see LICENSE for terms.
"""add orders and order lines

Revision ID: e4a8d2c6f1b3
Revises: f1c3e5a7b9d2
Create Date: 2026-06-02 09:51:44.283917

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = 'e4a8d2c6f1b3'
down_revision: Union[str, Sequence[str], None] = 'f1c3e5a7b9d2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'orders',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('reference_no', sa.String(30), nullable=False, unique=True, index=True),
        sa.Column('ward_id', sa.Integer, sa.ForeignKey('wards.id'),
                  nullable=False, index=True),
        sa.Column('supplier_id', sa.Integer, sa.ForeignKey('suppliers.id'),
                  nullable=False, index=True),
        sa.Column('status', sa.String(16), nullable=False, index=True),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.func.now(), index=True),
        sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('confirmed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('shipped_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('expected_delivery_date', sa.Date, nullable=True),
        sa.Column('delivered_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('on_time', sa.Boolean, nullable=True),
        sa.Column('shipment_mode', sa.String(20), nullable=True),
        sa.Column('freight_cost_sek', sa.Numeric(10, 2), nullable=True),
        sa.Column('notes', sa.Text, nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'order_lines',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('order_id', sa.Integer, sa.ForeignKey('orders.id'),
                  nullable=False, index=True),
        sa.Column('nplpackid', sa.String(14), sa.ForeignKey('packages.nplpackid'),
                  nullable=False, index=True),
        sa.Column('quantity_ordered', sa.Integer, nullable=False),
        sa.Column('quantity_shipped', sa.Integer, nullable=True),
        sa.Column('quantity_delivered', sa.Integer, nullable=True),
        sa.Column('unit_price_sek', sa.Numeric(12, 2), nullable=False),
        sa.Column('total_price_sek', sa.Numeric(14, 2), nullable=True),
        sa.Column('backorder', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table('order_lines')
    op.drop_table('orders')
