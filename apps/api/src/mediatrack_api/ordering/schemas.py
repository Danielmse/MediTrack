# Copyright 2026 Daniel Maturana — see LICENSE for terms.
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from .models import OrderStatus, StockTransactionType, WardType


class SupplierRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    code: str
    city: str | None
    region: str | None
    avg_transit_days: int


class WardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    code: str
    type: WardType
    specialty: str | None
    region: str
    bed_count: int | None
    preferred_supplier_id: int | None


class WardPage(BaseModel):
    items: list[WardRead]
    total: int
    limit: int
    offset: int


class OrderLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nplpackid: str
    medication_name: str | None = None
    pack_text: str | None = None
    quantity_ordered: int
    quantity_shipped: int | None
    quantity_delivered: int | None
    unit_price_sek: Decimal
    total_price_sek: Decimal | None
    backorder: bool


class OrderRead(BaseModel):
    """Order summary — no lines. Use GET /orders/{id} for lines."""
    model_config = ConfigDict(from_attributes=True)
    id: int
    reference_no: str
    ward_id: int
    supplier_id: int
    status: OrderStatus
    created_at: datetime
    submitted_at: datetime | None
    confirmed_at: datetime | None
    shipped_at: datetime | None
    expected_delivery_date: date | None
    delivered_at: datetime | None
    on_time: bool | None
    shipment_mode: str | None
    freight_cost_sek: Decimal | None


class OrderDetail(OrderRead):
    """Full order with line items."""
    lines: list[OrderLineRead] = []


class OrderPage(BaseModel):
    items: list[OrderRead]
    total: int
    limit: int
    offset: int


class StockCardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    ward_id: int
    nplpackid: str
    medication_name: str | None = None
    pack_text: str | None = None
    quantity_on_hand: int
    par_level: int | None
    max_level: int | None
    last_counted_at: datetime | None


class OrderByStatus(BaseModel):
    status: str
    count: int


class StockByType(BaseModel):
    type: str
    total: int
    below_par: int


class TopBelowParWard(BaseModel):
    ward_id: int
    ward_name: str
    ward_code: str
    ward_type: str
    below_par_count: int


class DashboardStats(BaseModel):
    total_wards: int
    active_packages: int
    below_par_items: int
    open_orders: int
    order_by_status: list[OrderByStatus]
    stock_by_type: list[StockByType]
    top_below_par_wards: list[TopBelowParWard]


class MonthlyOrderStat(BaseModel):
    month: str
    count: int
    on_time: int
    with_timing: int


class SupplierStat(BaseModel):
    supplier_name: str
    order_count: int


class OrderAnalytics(BaseModel):
    by_month: list[MonthlyOrderStat]
    by_supplier: list[SupplierStat]


class WardTypeStat(BaseModel):
    ward_type: str
    order_count: int


class TopWard(BaseModel):
    ward_id: int
    ward_name: str
    ward_code: str
    ward_type: str
    order_count: int


class MonthlyAvgUnits(BaseModel):
    month: str
    avg_lines: float


class RegionOrderCount(BaseModel):
    region: str
    order_count: int


class WardAnalytics(BaseModel):
    by_month: list[MonthlyOrderStat]
    by_type: list[WardTypeStat]
    top_wards: list[TopWard]
    avg_units_by_month: list[MonthlyAvgUnits]
    by_region_orders: list[RegionOrderCount]


class StockOverviewItem(BaseModel):
    ward_id: int
    ward_name: str
    ward_code: str
    nplpackid: str
    medication_name: str | None
    pack_text: str | None
    quantity_on_hand: int
    par_level: int | None
    max_level: int | None
    units_needed: int | None


class StockOverviewPage(BaseModel):
    items: list[StockOverviewItem]
    total: int
    limit: int
    offset: int


class StockTransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ward_id: int
    nplpackid: str
    type: StockTransactionType
    quantity: int
    order_id: int | None
    reference: str | None
    created_at: datetime
