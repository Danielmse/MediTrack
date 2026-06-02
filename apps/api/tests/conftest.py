import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, date, timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from mediatrack_api.catalog.models import (
    EMBEDDING_DIM,
    Medication,
    Package,
    Substance,
)
from mediatrack_api.database import Base, get_db_session
from mediatrack_api.main import app
from mediatrack_api.ordering.models import (
    Order,
    OrderLine,
    OrderStatus,
    StockCard,
    StockTransaction,
    StockTransactionType,
    Supplier,
    Ward,
    WardType,
)

# A throwaway database on the dev container — never the dev database itself.
TEST_DB = "mediatrack_test"
TEST_URL = f"postgresql+asyncpg://mediatrack:mediatrack@localhost:5434/{TEST_DB}"
ADMIN_URL = "postgresql+asyncpg://mediatrack:mediatrack@localhost:5434/postgres"

# Alvedon → paracetamol, Aspirin → acetylsalicylsyra; the rest carry no substance
# (a ~52% coverage gap in the real data), exercising the nullable foreign key.
SUBSTANCES = [
    {"mpa_id": "MPA1000000000001", "name_sv": "Paracetamol", "name_en": "Paracetamol"},
    {
        "mpa_id": "MPA1000000000002",
        "name_sv": "Acetylsalicylsyra",
        "name_en": "Acetylsalicylic acid",
    },
]

SEED = [
    {
        "nplid": "00000000000001",
        "name": "Alvedon",
        "atc": "N02BE01",
        "form": "TABLET",
        "form_name": "Tablett",
        "strength": "500 mg",
        "route": "Oral användning",
        "substance_mpa_id": "MPA1000000000001",
    },
    {
        "nplid": "00000000000002",
        "name": "Aspirin",
        "atc": "N02BA01",
        "form": "TABLET",
        "form_name": "Tablett",
        "strength": "500 mg",
        "route": "Oral användning",
        "substance_mpa_id": "MPA1000000000002",
    },
    {
        "nplid": "00000000000003",
        "name": "Furix",
        "atc": "C03CA01",
        "form": "TABLET",
        "form_name": "Tablett",
        "strength": "40 mg",
        "route": None,
    },
    # The pair below differ only by a literal '%': a LIKE wildcard for "5%" would
    # match both, a literal match only "Glukos 5%". Used to pin wildcard escaping.
    {
        "nplid": "00000000000004",
        "name": "Glukos 5%",
        "atc": "B05BA03",
        "form": "SOLINF",
        "form_name": "Infusionsvätska, lösning",
        "strength": "50 mg/ml",
        "route": None,
    },
    {
        "nplid": "00000000000005",
        "name": "Glukos 50 mg/ml",
        "atc": "B05BA03",
        "form": "SOLINF",
        "form_name": "Infusionsvätska, lösning",
        "strength": "50 mg/ml",
        "route": None,
    },
]

# Alvedon owns one of each status; Aspirin one active; Furix none. Dates are relative
# to today so the time-dependent status stays correct whenever the suite runs.
_PAST = date.today() - timedelta(days=30)
_FUTURE = date.today() + timedelta(days=30)
PACKAGES = [
    {
        "nplpackid": "00000000000011",
        "nplid": "00000000000001",
        "pack_text": "Blister, 20 tabletter",
        "withdrawal_date": None,
    },  # active
    {
        "nplpackid": "00000000000012",
        "nplid": "00000000000001",
        "pack_text": "Burk, 100 tabletter",
        "withdrawal_date": _PAST,
    },  # withdrawn
    {
        "nplpackid": "00000000000013",
        "nplid": "00000000000001",
        "pack_text": "Dospåse, 30 st",
        "withdrawal_date": _FUTURE,
    },  # scheduled
    {
        "nplpackid": "00000000000021",
        "nplid": "00000000000002",
        "pack_text": "Blister, 10 tabletter",
        "withdrawal_date": None,
    },  # active
]


async def _seed_ordering(session: AsyncSession) -> None:
    """Seed two suppliers, three wards, two orders with lines, and matching stock cards."""
    from datetime import date, datetime
    from decimal import Decimal

    s1 = Supplier(name="Tamro AB", code="TAM", city="Vantaa", avg_transit_days=1)
    s2 = Supplier(name="Oriola Sverige AB", code="ORI", city="Upplands Väsby", avg_transit_days=2)
    session.add_all([s1, s2])
    await session.flush()

    w1 = Ward(name="Kardiologavdelning 1", code="KAR-01", type=WardType.AVDELNING,
              specialty="Kardiologi", region="Stockholm", bed_count=28,
              preferred_supplier_id=s1.id)
    w2 = Ward(name="Akutmottagning", code="AKM-01", type=WardType.AKUTEN,
              specialty=None, region="Stockholm", bed_count=None,
              preferred_supplier_id=s1.id)
    w3 = Ward(name="Onkologimottagning", code="ONK-01", type=WardType.MOTTAGNING,
              specialty="Onkologi", region="Västra Götaland", bed_count=None,
              preferred_supplier_id=s2.id)
    session.add_all([w1, w2, w3])
    await session.flush()

    # A received order with two lines (one backorder)
    now = datetime(2024, 3, 15, 9, 0, tzinfo=UTC)
    o1 = Order(
        reference_no="ORD-2024-000001",
        ward_id=w1.id, supplier_id=s1.id,
        status=OrderStatus.RECEIVED,
        created_at=now,
        submitted_at=datetime(2024, 3, 15, 9, 5, tzinfo=UTC),
        confirmed_at=datetime(2024, 3, 15, 10, 0, tzinfo=UTC),
        shipped_at=datetime(2024, 3, 15, 14, 0, tzinfo=UTC),
        expected_delivery_date=date(2024, 3, 16),
        delivered_at=datetime(2024, 3, 16, 8, 30, tzinfo=UTC),
        on_time=True, shipment_mode="Road", freight_cost_sek=Decimal("85.00"),
    )
    # An in-route order
    o2 = Order(
        reference_no="ORD-2024-000002",
        ward_id=w2.id, supplier_id=s1.id,
        status=OrderStatus.IN_ROUTE,
        created_at=datetime(2024, 3, 18, 8, 0, tzinfo=UTC),
        submitted_at=datetime(2024, 3, 18, 8, 10, tzinfo=UTC),
        confirmed_at=datetime(2024, 3, 18, 9, 0, tzinfo=UTC),
        shipped_at=datetime(2024, 3, 18, 15, 0, tzinfo=UTC),
        expected_delivery_date=date(2024, 3, 19),
        shipment_mode="Road",
    )
    session.add_all([o1, o2])
    await session.flush()

    # Use the first two packages from the seed
    pack1 = "00000000000011"
    pack2 = "00000000000021"

    l1 = OrderLine(order_id=o1.id, nplpackid=pack1,
                   quantity_ordered=10, quantity_shipped=10, quantity_delivered=10,
                   unit_price_sek=Decimal("450.00"), total_price_sek=Decimal("4500.00"),
                   backorder=False)
    l2 = OrderLine(order_id=o1.id, nplpackid=pack2,
                   quantity_ordered=5, quantity_shipped=3, quantity_delivered=3,
                   unit_price_sek=Decimal("890.00"), total_price_sek=Decimal("2670.00"),
                   backorder=True)   # partial — 2 units backordered
    l3 = OrderLine(order_id=o2.id, nplpackid=pack1,
                   quantity_ordered=20, quantity_shipped=20, quantity_delivered=None,
                   unit_price_sek=Decimal("450.00"), total_price_sek=None, backorder=False)
    session.add_all([l1, l2, l3])
    await session.flush()

    # Stock cards (o1 was received, so ward 1 has stock)
    sc1 = StockCard(ward_id=w1.id, nplpackid=pack1,
                    quantity_on_hand=10, par_level=5, max_level=20)
    sc2 = StockCard(ward_id=w1.id, nplpackid=pack2,
                    quantity_on_hand=3, par_level=4, max_level=15)
    session.add_all([sc1, sc2])
    await session.flush()

    # Stock transactions backing the stock cards
    session.add_all([
        StockTransaction(ward_id=w1.id, nplpackid=pack1,
                         type=StockTransactionType.RECEIVE, quantity=10,
                         order_id=o1.id, reference="ORD-2024-000001"),
        StockTransaction(ward_id=w1.id, nplpackid=pack2,
                         type=StockTransactionType.RECEIVE, quantity=3,
                         order_id=o1.id, reference="ORD-2024-000001"),
    ])


def _unit_vector(axis: int) -> list[float]:
    """A distinct unit embedding along one axis. Seeding each medication with an orthogonal
    vector gives well-separated, deterministic embeddings, so semantic-search ranking is
    exercisable without calling the real model (the query vector is faked in the test)."""
    vector = [0.0] * EMBEDDING_DIM
    vector[axis] = 1.0
    return vector


async def _build_and_seed() -> None:
    """Create the test database if needed, build the schema, and seed it once."""
    admin = create_async_engine(ADMIN_URL, isolation_level="AUTOCOMMIT")
    try:
        async with admin.connect() as conn:
            exists = await conn.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": TEST_DB}
            )
            if not exists:
                await conn.execute(text(f'CREATE DATABASE "{TEST_DB}"'))
    finally:
        await admin.dispose()

    engine = create_async_engine(TEST_URL)
    try:
        async with engine.begin() as conn:
            # The migrations enable pgvector; create_all does not, so enable it here for
            # the medications.embedding (vector) column.
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            await conn.run_sync(Base.metadata.drop_all)  # one clean slate for the whole run
            await conn.run_sync(Base.metadata.create_all)
        async with async_sessionmaker(engine, expire_on_commit=False)() as session:
            session.add_all(Substance(**row) for row in SUBSTANCES)
            await session.flush()
            meds = [Medication(**row) for row in SEED]
            for axis, med in enumerate(meds):
                med.embedding = _unit_vector(axis)
            session.add_all(meds)
            await session.flush()
            session.add_all(Package(**row) for row in PACKAGES)
            await session.flush()
            await _seed_ordering(session)
            await session.commit()
    finally:
        await engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def seeded_database() -> None:
    """Build and seed the throwaway test database once for the suite. The tests are
    read-only, so a single shared seed is correct, simple, and fast."""
    asyncio.run(_build_and_seed())


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """An HTTP client bound to the app, reading the seeded test database."""
    engine = create_async_engine(TEST_URL)
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def override() -> AsyncIterator[AsyncSession]:
        async with sessions() as session:
            yield session

    app.dependency_overrides[get_db_session] = override
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest_asyncio.fixture
async def session() -> AsyncIterator[AsyncSession]:
    """A read session on the seeded test database, for exercising the model directly."""
    engine = create_async_engine(TEST_URL)
    async with async_sessionmaker(engine, expire_on_commit=False)() as db_session:
        yield db_session
    await engine.dispose()
