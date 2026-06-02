from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    ColumnElement,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    case,
    func,
    or_,
)
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base

# One embedding per medication (the purchasable product), produced by Qwen3-Embedding-0.6B.
EMBEDDING_DIM = 1024


class Medication(Base):
    """A medicinal product from the Swedish NPL register -- one row per nplid.

    This is the clinical identity a care unit searches by (name, ATC, form).
    Orderable packages and stock attach later, at the package (nplpackid) level.
    Fields and nullability follow the profiling in notebooks/explore_npl.ipynb.
    """

    __tablename__ = "medications"

    # nplid is the stable national product identifier -- used directly as the key.
    nplid: Mapped[str] = mapped_column(String(14), primary_key=True)

    name: Mapped[str] = mapped_column(String)
    atc: Mapped[str] = mapped_column(String(8), index=True)  # ATC code (≤8); the main search facet

    # form/route are NPL lexicon codes. We validate them against the lexicons at
    # ingest (see mediatrack_api.ingest) rather than as DB enums: the code sets are
    # large and governed upstream, so the lexicon -- not the schema -- is the authority.
    form: Mapped[str] = mapped_column(String(6))  # form code, e.g. TABLET
    form_name: Mapped[str] = mapped_column(String)  # decoded form, e.g. Tablett

    strength: Mapped[str | None] = mapped_column(String)  # ~6% missing (combination products)
    route: Mapped[str | None] = mapped_column(String)  # decoded route name; ~47% absent

    # The product-level substance descriptor -- what the medicine contains, named as a
    # whole (combinations are a single entry). ~52% of products carry one, so it is a
    # nullable FK; the substance set is loaded first. See explore_substances.ipynb.
    substance_mpa_id: Mapped[str | None] = mapped_column(
        String(16), ForeignKey("substances.mpa_id"), index=True
    )

    # One vector per product, composed from its identity, substance, and clinical document
    # text (Qwen3-Embedding-0.6B, 1024-dim) -- for semantic search. Populated after ingest.
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Substance(Base):
    """An active substance (or named combination) from the NPL substance lexicon.

    What a medicine contains, named as a whole -- a combination such as
    "Adapalen + bensoylperoxid" is a single entry, not split into parts. A flat
    reference table that medications link to (at most one each); the per-ingredient
    composition is deliberately not modelled because its codes resolve to no name.
    See notebooks/explore_substances.ipynb.
    """

    __tablename__ = "substances"

    mpa_id: Mapped[str] = mapped_column(String(16), primary_key=True)  # e.g. MPA1000000000000
    name_sv: Mapped[str] = mapped_column(String)
    name_en: Mapped[str | None] = mapped_column(String)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class PackageStatus(StrEnum):
    """Where a package sits in its lifecycle, derived from its withdrawal date."""

    ACTIVE = "active"  # no withdrawal date
    SCHEDULED = "scheduled"  # withdrawal date in the future -- still orderable until then
    WITHDRAWN = "withdrawn"  # withdrawal date today or in the past


class Package(Base):
    """An orderable package (SKU) under a medicinal product -- one row per nplpackid.

    The package is what a ward actually stocks and orders. Each medication (nplid)
    owns many. Orderability is *time-dependent*: a package carries an optional
    withdrawal date, and whether it is orderable depends on that date relative to
    today -- so we store the date (the fact) and derive status/orderable from it,
    never a stored flag that goes stale. See notebooks/explore_packages.ipynb.
    """

    __tablename__ = "packages"

    nplpackid: Mapped[str] = mapped_column(String(14), primary_key=True)
    nplid: Mapped[str] = mapped_column(String(14), ForeignKey("medications.nplid"), index=True)
    pack_text: Mapped[str] = mapped_column(String)  # human pack description, e.g. blister of 20

    # The single stored fact (~52% of packages carry one); status/orderable derive from it.
    withdrawal_date: Mapped[date | None] = mapped_column(Date, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    @hybrid_property
    def status(self) -> PackageStatus:
        if self.withdrawal_date is None:
            return PackageStatus.ACTIVE
        return (
            PackageStatus.WITHDRAWN
            if self.withdrawal_date <= date.today()
            else PackageStatus.SCHEDULED
        )

    @status.inplace.expression
    @classmethod
    def _status_expression(cls) -> ColumnElement[PackageStatus]:
        return case(
            (cls.withdrawal_date.is_(None), PackageStatus.ACTIVE),
            (cls.withdrawal_date <= func.current_date(), PackageStatus.WITHDRAWN),
            else_=PackageStatus.SCHEDULED,
        )

    @hybrid_property
    def orderable(self) -> bool:
        return self.withdrawal_date is None or self.withdrawal_date > date.today()

    @orderable.inplace.expression
    @classmethod
    def _orderable_expression(cls) -> ColumnElement[bool]:
        return or_(cls.withdrawal_date.is_(None), cls.withdrawal_date > func.current_date())


class Document(Base):
    """A clinical product document -- currently the SmPC (produktresumé), the source of
    indications, dosing, and side effects. One row per *unique* PDF: the same SmPC is
    reused across product variants, so documents are deduplicated and linked to
    medications many-to-many through `medication_documents`.

    The PDF itself lives in object storage (`object_key` → SeaweedFS); the row keeps
    the searchable `text` and metadata. `sha256`, `object_key`, and `text` are filled
    when the blob is stored, so they are nullable until then. See explore_documents.ipynb.
    """

    __tablename__ = "documents"

    # A stable id derived from the source link (the fetcher names the file the same way).
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    typ: Mapped[str] = mapped_column(String(8))  # SmPC, PL, EPAR, … (SmPC for now)
    language: Mapped[str] = mapped_column(String)  # Svensk / Engelsk
    version_date: Mapped[date | None] = mapped_column(Date)  # approval date; absent for some
    name: Mapped[str] = mapped_column(String)  # the document's name
    source_url: Mapped[str] = mapped_column(String)  # the open-data PDF link

    sha256: Mapped[str | None] = mapped_column(String(64))  # content hash, set when stored
    object_key: Mapped[str | None] = mapped_column(String)  # key into the object store
    text: Mapped[str | None] = mapped_column(Text)  # extracted clinical text, for search/embedding

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class MedicationDocument(Base):
    """The many-to-many link between a medication and a document: one SmPC can serve
    many product variants, and a medication can carry several (versions/forms)."""

    __tablename__ = "medication_documents"

    nplid: Mapped[str] = mapped_column(
        String(14), ForeignKey("medications.nplid"), primary_key=True
    )
    document_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("documents.id"), primary_key=True
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# ---------------------------------------------------------------------------
# Ordering domain -- wards, suppliers, orders, stock
# Schema follows OpenLMIS conventions (the WHO/USAID reference implementation)
# with distributions calibrated from CAPO health-department procurement data.
# ---------------------------------------------------------------------------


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
