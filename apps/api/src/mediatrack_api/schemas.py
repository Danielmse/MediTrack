from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from .models import OrderStatus, PackageStatus, StockTransactionType, WardType


class SubstanceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    mpa_id: str
    name_sv: str
    name_en: str | None


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    language: str
    version_date: date | None
    text: str | None


class MedicationDetails(BaseModel):
    """Substance and linked clinical documents for a single medication."""
    substance: SubstanceRead | None
    documents: list[DocumentRead]


class MedicationRead(BaseModel):
    """A medication as returned by the API — the clinical identity from NPL."""

    model_config = ConfigDict(from_attributes=True)

    nplid: str
    name: str
    atc: str
    form: str
    form_name: str
    strength: str | None
    route: str | None
    substance_name: str | None = None


class MedicationHit(MedicationRead):
    """A semantic-search result: a medication with its relevance score (1 = identical,
    0 = unrelated), derived from the cosine similarity of the query and product vectors."""

    score: float


class MedicationPage(BaseModel):
    """A page of medications together with the total matching the filters."""

    items: list[MedicationRead]
    total: int
    limit: int
    offset: int


class PackageRead(BaseModel):
    """A package (orderable SKU) under a medication, as returned by the API.

    `status` and `orderable` are derived from `withdrawal_date` (a future date means
    the pack is scheduled for withdrawal but still orderable today).
    """

    model_config = ConfigDict(from_attributes=True)

    nplpackid: str
    nplid: str
    pack_text: str
    withdrawal_date: date | None
    status: PackageStatus
    orderable: bool


# ---------------------------------------------------------------------------
# Ordering domain schemas
# ---------------------------------------------------------------------------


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
    quantity_on_hand: int
    par_level: int | None
    max_level: int | None
    last_counted_at: datetime | None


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
