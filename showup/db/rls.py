from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@asynccontextmanager
async def rls_context(session: AsyncSession, user_id: str) -> AsyncGenerator[None, None]:
    """Set the RLS context for the duration of the block.

    Every DB operation inside this context runs as the given user_id,
    enforced by PostgreSQL Row-Level Security policies.
    """
    await session.execute(
        text("SET LOCAL app.current_user_id = :user_id"),
        {"user_id": user_id},
    )
    yield
