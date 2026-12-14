"""Runs the real Alembic migrations against PostgreSQL (studio_test)."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from app.config import Settings
from app.db.models import Base

pytestmark = pytest.mark.db

TEST_URL = Settings().test_database_url  # env var, or the local .env
SERVER_DIR = Path(__file__).resolve().parents[2]
EXPECTED_TABLES = {
    "users", "oauth_clients", "oauth_codes", "oauth_refresh_tokens", "host_connections",
    "credit_accounts", "ledger_entries", "stripe_events", "jobs", "job_events",
    "assets", "scheduled_posts", "audit_log",
}  # fmt: skip


@pytest.fixture
def alembic_cfg() -> Config:
    if not TEST_URL:
        pytest.skip("TEST_DATABASE_URL not set")
    cfg = Config(str(SERVER_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(SERVER_DIR / "migrations"))
    cfg.attributes["database_url"] = TEST_URL
    cfg.attributes["configure_logger"] = False
    return cfg


def _tables(cfg: Config) -> set[str]:
    import asyncio

    from sqlalchemy.ext.asyncio import create_async_engine

    async def go() -> set[str]:
        engine = create_async_engine(cfg.attributes["database_url"])
        async with engine.connect() as conn:
            names = await conn.run_sync(lambda c: set(inspect(c).get_table_names()))
        await engine.dispose()
        return names

    return asyncio.run(go())


def test_upgrade_creates_all_13_tables_and_downgrade_removes_them(alembic_cfg: Config) -> None:
    command.downgrade(alembic_cfg, "base")
    command.upgrade(alembic_cfg, "head")
    tables = _tables(alembic_cfg) - {"alembic_version"}
    assert tables == EXPECTED_TABLES
    command.downgrade(alembic_cfg, "base")
    assert _tables(alembic_cfg) - {"alembic_version"} == set()
    command.upgrade(alembic_cfg, "head")  # leave the test DB migrated


def test_models_match_expected_tables() -> None:
    assert set(Base.metadata.tables) == EXPECTED_TABLES
