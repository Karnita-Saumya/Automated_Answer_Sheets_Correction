"""Test configuration.

- Unit tests run anywhere (no database, no Redis, no network).
- Tests marked `integration` need PostgreSQL at TEST_DATABASE_URL and are skipped when it
  is unreachable. Inside Docker Compose it is always available:
      docker compose exec api pytest
- No test ever calls the real Gemini API (RUN_LIVE_GEMINI_TESTS gates those, Phase 2+).
"""

import asyncio
import os
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest

# Must happen before any `app` import so cached settings/engines point at the test DB.
os.environ["APP_ENV"] = "test"
os.environ["LOG_JSON"] = "false"
_TEST_DB_URL = os.environ.get("TEST_DATABASE_URL")
if _TEST_DB_URL:
    os.environ["DATABASE_URL"] = _TEST_DB_URL

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _database_reachable(url: str) -> bool:
    import asyncpg

    dsn = url.replace("postgresql+asyncpg://", "postgresql://", 1)

    async def probe() -> None:
        conn = await asyncpg.connect(dsn, timeout=3)
        await conn.close()

    try:
        asyncio.run(probe())
    except Exception:  # noqa: BLE001
        return False
    return True


_DB_AVAILABLE = bool(_TEST_DB_URL) and _database_reachable(_TEST_DB_URL)


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if _DB_AVAILABLE:
        return
    reason = "TEST_DATABASE_URL not set or PostgreSQL unreachable"
    for item in items:
        if "integration" in item.keywords:
            item.add_marker(pytest.mark.skip(reason=reason))


def alembic_config():  # noqa: ANN201
    from alembic.config import Config

    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", _TEST_DB_URL or "")
    cfg.attributes["configure_logger"] = False
    return cfg


@pytest.fixture(scope="session")
def migrated_db() -> Iterator[None]:
    """Fresh schema for the whole session: downgrade to base, then upgrade to head."""
    if not _DB_AVAILABLE:
        pytest.skip("PostgreSQL test database unavailable")
    from alembic import command

    cfg = alembic_config()
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    yield


@pytest.fixture
async def db_session(migrated_db: None) -> AsyncIterator["object"]:
    from app.database.connection import get_async_sessionmaker

    async with get_async_sessionmaker()() as session:
        yield session
