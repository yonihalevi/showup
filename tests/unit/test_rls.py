"""Unit tests for the RLS context manager — no DB required."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from showup.db.rls import rls_context


@pytest.mark.asyncio
async def test_rls_context_sets_user_id():
    """rls_context must SET LOCAL app.current_user_id before yielding."""
    session = MagicMock()
    session.execute = AsyncMock()

    user_id = "11111111-1111-1111-1111-111111111111"

    async with rls_context(session, user_id):
        pass

    session.execute.assert_called_once()
    sql = str(session.execute.call_args[0][0])
    assert "SET LOCAL" in sql
    assert user_id in sql


@pytest.mark.asyncio
async def test_rls_context_rejects_invalid_uuid():
    """rls_context must raise ValueError for non-UUID strings (injection guard)."""
    session = MagicMock()
    session.execute = AsyncMock()

    with pytest.raises(ValueError):
        async with rls_context(session, "not-a-uuid"):
            pass

    session.execute.assert_not_called()
