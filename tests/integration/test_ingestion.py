"""Integration tests: ingestion pipeline writes fixture data to the DB.

Exercises the full run_sync() path:
  FakeConnector.fetch() → normalize() → upsert → sync_state cursor update

Each test creates its own engine + connection so there are no cross-test or
cross-loop asyncpg issues. Changes are rolled back after each test via an
explicit SAVEPOINT, leaving the schema intact.

Run with -s to see the per-step trace.
"""

import json
import os
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from showup.connectors.stubs.fake_calendar import FakeCalendarConnector
from showup.connectors.stubs.fake_gmail import FakeGmailConnector
from showup.connectors.sync_runner import run_sync
from showup.db.rls import rls_context

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://showup:showup@localhost:5433/showup_test",
)

FIXTURES_DIR = Path(__file__).parent / "fixtures"

USER_A = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
USER_B = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"


def load_fixture(scenario: str) -> dict:
    with open(FIXTURES_DIR / f"{scenario}.json") as f:
        return json.load(f)


@pytest.fixture
async def db() -> AsyncSession:
    """Function-scoped session with isolated transaction that rolls back after the test.

    Creates its own engine per test so asyncpg connections are bound to the
    current test's event loop — no cross-loop RuntimeErrors.

    Switches to showup_app role so RLS policies are enforced.
    The showup connection user is a PostgreSQL superuser (from Docker POSTGRES_USER),
    and superusers bypass RLS even with FORCE — so we must downgrade to showup_app.
    """
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    try:
        async with engine.connect() as conn:
            await conn.execute(text("BEGIN"))
            # Drop from superuser to app role so RLS is enforced
            await conn.execute(text("SET LOCAL ROLE showup_app"))
            await conn.execute(text("SAVEPOINT test_sp"))
            session = AsyncSession(bind=conn, join_transaction_mode="create_savepoint")
            try:
                yield session
            finally:
                await session.close()
            await conn.execute(text("ROLLBACK TO SAVEPOINT test_sp"))
            await conn.execute(text("ROLLBACK"))
    finally:
        await engine.dispose()


# ─── Messages land in the DB ─────────────────────────────────────────────────


async def test_run_sync__gmail__messages_written_to_db(db: AsyncSession):
    """[FLOW] FakeGmailConnector → run_sync → messages table"""
    fixture = load_fixture("needs_reply")
    expected_messages = fixture["input_messages"]

    print(f"\n[needs_reply] syncing {len(expected_messages)} fixture message(s) for user_a")

    async with rls_context(db, USER_A):
        result = await run_sync(db, USER_A, FakeGmailConnector("needs_reply"))

    print(
        f"  → SyncResult: {result.messages_written} messages written, cursor_updated={result.cursor_updated}"
    )
    assert result.messages_written == len(expected_messages)
    assert result.events_written == 0
    assert result.cursor_updated is True

    async with rls_context(db, USER_A):
        rows = (
            await db.execute(
                text(
                    "SELECT external_id, sender_email, subject FROM messages "
                    "WHERE user_id = :uid ORDER BY received_at"
                ),
                {"uid": USER_A},
            )
        ).fetchall()

    print(f"  → DB rows: {rows}")
    assert len(rows) == len(expected_messages)
    for row, exp in zip(rows, expected_messages):
        assert row[0] == exp["external_id"]
        assert row[1] == exp["sender_email"]
        assert row[2] == exp.get("subject")
        print(f"    → {row[0]}: sender={row[1]}, subject={row[2]} ✓")


async def test_run_sync__calendar__events_written_to_db(db: AsyncSession):
    """[FLOW] FakeCalendarConnector → run_sync → events table"""
    fixture = load_fixture("needs_summary")
    expected_events = fixture["input_events"]

    print(f"\n[needs_summary] syncing {len(expected_events)} fixture event(s) for user_a")

    async with rls_context(db, USER_A):
        result = await run_sync(db, USER_A, FakeCalendarConnector("needs_summary"))

    print(f"  → SyncResult: {result.events_written} events written")
    assert result.events_written == len(expected_events)
    assert result.messages_written == 0

    async with rls_context(db, USER_A):
        rows = (
            await db.execute(
                text(
                    "SELECT external_id, title FROM events WHERE user_id = :uid ORDER BY start_time"
                ),
                {"uid": USER_A},
            )
        ).fetchall()

    print(f"  → DB rows: {rows}")
    assert len(rows) == len(expected_events)
    for row, exp in zip(rows, expected_events):
        assert row[0] == exp["external_id"]
        assert row[1] == exp.get("title")
        print(f"    → {row[0]}: title={row[1]} ✓")


# ─── Idempotency: re-sync produces no duplicates ─────────────────────────────


async def test_run_sync__idempotent__re_sync_produces_no_duplicates(db: AsyncSession):
    """[FLOW] Syncing the same fixture twice → exactly the same rows, no duplicates"""
    print("\n[needs_reply] first sync")
    async with rls_context(db, USER_A):
        r1 = await run_sync(db, USER_A, FakeGmailConnector("needs_reply"))
    print(f"  → first sync: {r1.messages_written} messages written")

    print("[needs_reply] second sync (same fixture — should write 0 new rows)")
    async with rls_context(db, USER_A):
        r2 = await run_sync(db, USER_A, FakeGmailConnector("needs_reply"))
    print(f"  → second sync: {r2.messages_written} messages written (expected 0)")

    async with rls_context(db, USER_A):
        count = (
            await db.execute(
                text("SELECT COUNT(*) FROM messages WHERE user_id = :uid"),
                {"uid": USER_A},
            )
        ).scalar()

    fixture = load_fixture("needs_reply")
    expected_count = len(fixture["input_messages"])

    print(f"  → total rows in DB: {count} (expected {expected_count})")
    assert count == expected_count, "Re-sync must not insert duplicate rows"
    assert r2.messages_written == 0, "Second sync should write 0 new messages"
    print("  → idempotent upsert ✓")


# ─── Cursor updated after sync ───────────────────────────────────────────────


async def test_run_sync__cursor_written_to_sync_state(db: AsyncSession):
    """[FLOW] After sync, sync_state.cursor is set for (user_id, connector_type)"""
    print("\n[needs_reply] syncing — cursor should be written")

    async with rls_context(db, USER_A):
        await run_sync(db, USER_A, FakeGmailConnector("needs_reply"))

    async with rls_context(db, USER_A):
        row = (
            await db.execute(
                text(
                    "SELECT cursor FROM sync_state "
                    "WHERE user_id = :uid AND connector_type = 'gmail'"
                ),
                {"uid": USER_A},
            )
        ).fetchone()

    print(f"  → sync_state.cursor = {row[0] if row else None}")
    assert row is not None, "sync_state row must exist after sync"
    assert row[0] is not None, "cursor must be set"
    print("  → cursor written to sync_state ✓")


# ─── Multi-user isolation ─────────────────────────────────────────────────────


async def test_run_sync__multi_user_isolation(db: AsyncSession):
    """[FLOW] user_a's sync does not affect user_b's message rows (RLS isolation)"""
    print("\n[multi_user_isolation] syncing for both users")

    fixture = load_fixture("multi_user_isolation")
    user_a_messages = fixture["input_messages"]

    async with rls_context(db, USER_A):
        r_a = await run_sync(db, USER_A, FakeGmailConnector("multi_user_isolation"))
    print(f"  → user_a synced: {r_a.messages_written} messages")

    # user_b gets the same fixture — same external_ids but different user_id
    async with rls_context(db, USER_B):
        r_b = await run_sync(db, USER_B, FakeGmailConnector("multi_user_isolation"))
    print(f"  → user_b synced: {r_b.messages_written} messages")

    # user_b querying for user_a's rows must return nothing (RLS)
    async with rls_context(db, USER_B):
        b_rows = (
            await db.execute(
                text("SELECT user_id FROM messages WHERE user_id = :uid"),
                {"uid": USER_A},
            )
        ).fetchall()

    print(f"  → user_b querying for user_a rows: {b_rows} (expected [])")
    assert b_rows == [], f"RLS leak: user_b can see user_a's messages: {b_rows}"
    print("  → multi-user isolation enforced ✓")

    async with rls_context(db, USER_A):
        a_count = (
            await db.execute(
                text("SELECT COUNT(*) FROM messages WHERE user_id = :uid"),
                {"uid": USER_A},
            )
        ).scalar()
    async with rls_context(db, USER_B):
        b_count = (
            await db.execute(
                text("SELECT COUNT(*) FROM messages WHERE user_id = :uid"),
                {"uid": USER_B},
            )
        ).scalar()

    print(f"  → user_a message count: {a_count}, user_b message count: {b_count}")
    assert a_count == len(user_a_messages)
    assert b_count == len(user_a_messages)  # same fixture, same message count
    print("  → each user sees only their own messages ✓")
