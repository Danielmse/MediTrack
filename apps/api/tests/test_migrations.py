import asyncio

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, inspect, text
from sqlalchemy.ext.asyncio import create_async_engine

from mediatrack_api import config
from mediatrack_api.database import Base

# A throwaway database, separate from the app's and the API tests', so the real
# migration chain can run end to end without touching anything else.
MIGRATION_DB = "mediatrack_migrationtest"
ADMIN_URL = "postgresql+asyncpg://mediatrack:mediatrack@localhost:5434/postgres"
MIGRATION_URL = f"postgresql+asyncpg://mediatrack:mediatrack@localhost:5434/{MIGRATION_DB}"


async def _recreate_database() -> None:
    engine = create_async_engine(ADMIN_URL, isolation_level="AUTOCOMMIT")
    try:
        async with engine.connect() as conn:
            await conn.execute(text(f'DROP DATABASE IF EXISTS "{MIGRATION_DB}"'))
            await conn.execute(text(f'CREATE DATABASE "{MIGRATION_DB}"'))
    finally:
        await engine.dispose()


def _table_names(sync_conn: Connection) -> set[str]:
    return set(inspect(sync_conn).get_table_names())


async def _tables() -> set[str]:
    engine = create_async_engine(MIGRATION_URL)
    try:
        async with engine.connect() as conn:
            return await conn.run_sync(_table_names)
    finally:
        await engine.dispose()


def test_migrations_build_the_models_schema(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run the actual Alembic chain (not Base.metadata.create_all) on a fresh
    database and confirm it produces every table the models declare."""
    asyncio.run(_recreate_database())
    # env.py builds the URL from settings; point it at the throwaway migration DB.
    monkeypatch.setattr(config.settings, "database_url", MIGRATION_URL)
    command.upgrade(Config("alembic.ini"), "head")

    tables = asyncio.run(_tables())
    assert set(Base.metadata.tables) <= tables
    assert "alembic_version" in tables
