import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@asynccontextmanager
async def rls_context(session: AsyncSession, user_id: str) -> AsyncGenerator[None, None]:
    """Set the RLS context for the duration of the block.

    Every DB operation inside this context runs as the given user_id,
    enforced by PostgreSQL Row-Level Security policies.

    PostgreSQL SET LOCAL does not accept parameterized values, so the UUID is
    validated and then inlined into the SQL string.
    """
    # Validate — raises ValueError if not a valid UUID, preventing injection
    uuid.UUID(user_id)
    await session.execute(text(f"SET LOCAL app.current_user_id = '{user_id}'"))
    yield
