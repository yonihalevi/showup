import os

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from showup.db.models import Base

TEST_DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+asyncpg://showup:showup@localhost:5433/showup_test",
)


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="session")
async def engine():
    _engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    yield _engine
    await _engine.dispose()


@pytest.fixture
async def db(engine) -> AsyncSession:
    """Provide a test DB session that rolls back after each test."""
    async with engine.begin() as conn:
        # Wrap in a savepoint so we can roll back without dropping schema
        async with AsyncSession(bind=conn) as session:
            yield session
            await session.rollback()
