"""Unit tests for the RLS context manager — no DB required."""

import pytest
from unittest.mock import AsyncMock, MagicMock, call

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
    call_args = session.execute.call_args
    # The SQL text should contain SET LOCAL
    assert "SET LOCAL" in str(call_args[0][0])
    assert call_args[0][1]["user_id"] == user_id
