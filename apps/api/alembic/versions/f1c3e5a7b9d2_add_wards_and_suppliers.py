# Copyright 2026 Daniel Maturana — see LICENSE for terms.
"""add wards, suppliers, and supplier price catalog

Revision ID: f1c3e5a7b9d2
Revises: a8c1f3e7b2d4
Create Date: 2026-06-02 09:38:14.293047

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = 'f1c3e5a7b9d2'
down_revision: Union[str, Sequence[str], None] = 'a8c1f3e7b2d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'suppliers',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String, nullable=False),
        sa.Column('code', sa.String(20), nullable=False, unique=True),
        sa.Column('org_nr', sa.String(13), nullable=True),
        sa.Column('city', sa.String, nullable=True),
        sa.Column('region', sa.String, nullable=True),
        sa.Column('avg_transit_days', sa.Integer, nullable=False, server_default='2'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'wards',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String, nullable=False),
        sa.Column('code', sa.String(20), nullable=False, unique=True),
        sa.Column('type', sa.String(16), nullable=False),
        sa.Column('specialty', sa.String, nullable=True),
        sa.Column('region', sa.String, nullable=False),
        sa.Column('bed_count', sa.Integer, nullable=True),
        sa.Column('preferred_supplier_id', sa.Integer,
                  sa.ForeignKey('suppliers.id'), nullable=True, index=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'supplier_prices',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('supplier_id', sa.Integer,
                  sa.ForeignKey('suppliers.id'), nullable=False, index=True),
        sa.Column('nplpackid', sa.String(14),
                  sa.ForeignKey('packages.nplpackid'), nullable=False, index=True),
        sa.Column('tier_min_qty', sa.Integer, nullable=False, server_default='1'),
        sa.Column('unit_price_sek', sa.Numeric(12, 2), nullable=False),
        sa.Column('valid_from', sa.Date, nullable=False),
        sa.Column('valid_to', sa.Date, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table('supplier_prices')
    op.drop_table('wards')
    op.drop_table('suppliers')
