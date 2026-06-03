# Copyright 2026 Daniel Maturana — see LICENSE for terms.
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class WardType(StrEnum):
    AVDELNING = "avdelning"      # inpatient ward
    MOTTAGNING = "mottagning"    # outpatient clinic
    IVA = "iva"                  # intensive care
    VARDCENTRAL = "vardcentral"  # primary care centre
    ALDREBOENDE = "aldreboende"  # nursing home
    AKUTEN = "akuten"            # emergency department


class OrderStatus(StrEnum):
    """Order lifecycle following the OpenLMIS fulfillment status enum."""
    CREATING = "creating"
    ORDERED = "ordered"        # submitted to supplier
    FULFILLING = "fulfilling"  # supplier is processing
    SHIPPED = "shipped"        # left supplier warehouse
    IN_ROUTE = "in_route"      # in transit
    RECEIVED = "received"      # delivered and accepted
    CANCELLED = "cancelled"


class StockTransactionType(StrEnum):
    RECEIVE = "receive"      # goods arrived from order
    DISPENSE = "dispense"    # issued to clinical use
    ADJUST = "adjust"        # stock count correction
    RETURN = "return"        # returned to supplier or pharmacy
    EXPIRED = "expired"      # written off on expiry
    TRANSFER = "transfer"    # moved between wards


class Ward(Base):
    """A care unit (vårdenhet) -- the organisational unit that holds stock and places orders.

    282 wards cover hospitals, clinics, primary care centres, and nursing homes across
    a Swedish region. preferred_supplier_id records the framework-agreement distributor.
    """

    __tablename__ = "wards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    type: Mapped[WardType] = mapped_column(String(16))
    specialty: Mapped[str | None] = mapped_column(String)
    region: Mapped[str] = mapped_column(String)
    bed_count: Mapped[int | None] = mapped_column(Integer)
    preferred_supplier_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("suppliers.id"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Supplier(Base):
    """A pharmaceutical distributor. avg_transit_days drives expected_delivery_date on orders."""

    __tablename__ = "suppliers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    org_nr: Mapped[str | None] = mapped_column(String(13))
    city: Mapped[str | None] = mapped_column(String)
    region: Mapped[str | None] = mapped_column(String)
    avg_transit_days: Mapped[int] = mapped_column(Integer, default=2)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class SupplierPrice(Base):
    """Volume-tiered price list: one row per supplier x package x quantity break.

    tier_min_qty marks the lower bound of the tier (1, 10, 50, 100). The applicable
    price is the row with the highest tier_min_qty that does not exceed the ordered
    quantity. valid_from/valid_to model framework-agreement periods (1-2 year contracts).
    """

    __tablename__ = "supplier_prices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    supplier_id: Mapped[int] = mapped_column(Integer, ForeignKey("suppliers.id"), index=True)
    nplpackid: Mapped[str] = mapped_column(
        String(14), ForeignKey("packages.nplpackid"), index=True
    )
    tier_min_qty: Mapped[int] = mapped_column(Integer, default=1)
    unit_price_sek: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    valid_from: Mapped[date] = mapped_column(Date)
    valid_to: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Order(Base):
    """A purchase order from a ward to a supplier.

    Status lifecycle (OpenLMIS): CREATING → ORDERED → FULFILLING → SHIPPED → IN_ROUTE → RECEIVED.
    on_time records whether delivered_at ≤ expected_delivery_date.
    shipment_mode and freight_cost_sek are populated when shipped, mirroring USAID SCMS fields.
    """

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    reference_no: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    ward_id: Mapped[int] = mapped_column(Integer, ForeignKey("wards.id"), index=True)
    supplier_id: Mapped[int] = mapped_column(Integer, ForeignKey("suppliers.id"), index=True)
    status: Mapped[OrderStatus] = mapped_column(String(16), index=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    shipped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expected_delivery_date: Mapped[date | None] = mapped_column(Date)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    on_time: Mapped[bool | None] = mapped_column(Boolean)

    shipment_mode: Mapped[str | None] = mapped_column(String(20))   # Road/Air/Cold-chain
    freight_cost_sek: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    notes: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class OrderLine(Base):
    """One package line in a purchase order with locked unit price.

    quantity_ordered → quantity_shipped (partial backorder possible) → quantity_delivered
    (rejected goods reduce this). total_price_sek = quantity_delivered x unit_price_sek.
    """

    __tablename__ = "order_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(Integer, ForeignKey("orders.id"), index=True)
    nplpackid: Mapped[str] = mapped_column(
        String(14), ForeignKey("packages.nplpackid"), index=True
    )
    quantity_ordered: Mapped[int] = mapped_column(Integer)
    quantity_shipped: Mapped[int | None] = mapped_column(Integer)
    quantity_delivered: Mapped[int | None] = mapped_column(Integer)
    unit_price_sek: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    total_price_sek: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    backorder: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class StockCard(Base):
    """Current on-hand inventory for one ward x package.

    par_level is the reorder point; an order is triggered for (max_level - on_hand) units
    when on_hand < par_level. quantity_on_hand reflects the running sum of StockTransactions --
    it is never written directly, always derived from the transaction trail.
    """

    __tablename__ = "stock_cards"

    ward_id: Mapped[int] = mapped_column(Integer, ForeignKey("wards.id"), primary_key=True)
    nplpackid: Mapped[str] = mapped_column(
        String(14), ForeignKey("packages.nplpackid"), primary_key=True
    )
    quantity_on_hand: Mapped[int] = mapped_column(Integer, default=0)
    par_level: Mapped[int | None] = mapped_column(Integer)
    max_level: Mapped[int | None] = mapped_column(Integer)
    last_counted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class StockTransaction(Base):
    """Immutable audit trail of every stock movement.

    quantity is signed: positive = inbound (receive, return), negative = outbound
    (dispense, expired, transfer-out). The running sum equals current on-hand.
    order_id links receive/return transactions to their originating order.
    """

    __tablename__ = "stock_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ward_id: Mapped[int] = mapped_column(Integer, ForeignKey("wards.id"), index=True)
    nplpackid: Mapped[str] = mapped_column(
        String(14), ForeignKey("packages.nplpackid"), index=True
    )
    type: Mapped[StockTransactionType] = mapped_column(String(16))
    quantity: Mapped[int] = mapped_column(Integer)  # positive = in, negative = out
    order_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("orders.id"), index=True)
    reference: Mapped[str | None] = mapped_column(String(60))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
