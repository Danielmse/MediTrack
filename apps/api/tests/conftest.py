import asyncio
from collections.abc import AsyncIterator
from datetime import date, timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from mediatrack_api.database import Base, get_db_session
from mediatrack_api.main import app
from mediatrack_api.models import EMBEDDING_DIM, Medication, Package, Substance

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
            await session.flush()  # substances before medications, for the foreign key
            meds = [Medication(**row) for row in SEED]
            for axis, med in enumerate(meds):
                med.embedding = _unit_vector(axis)  # orthogonal per medication
            session.add_all(meds)
            await session.flush()  # medications before packages, for the foreign key
            session.add_all(Package(**row) for row in PACKAGES)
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
