"""Integration test: verify the migration ran and all expected tables exist."""

import os

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import create_async_engine

DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://showup:showup@localhost:5433/showup_test",
)

EXPECTED_TABLES = {
    "users",
    "connector_credentials",
    "sync_state",
    "messages",
    "events",
    "contacts",
    "topics",
    "message_topics",
    "topic_embeddings",
    "topic_state",
    "user_profile",
    "actions",
    "audit_log",
}

RLS_TABLES = EXPECTED_TABLES - {"users", "message_topics"}


@pytest.fixture
async def engine():
    _engine = create_async_engine(DATABASE_URL, echo=False)
    yield _engine
    await _engine.dispose()


@pytest.mark.asyncio
async def test_all_tables_exist(engine):
    async with engine.connect() as conn:
        table_names = await conn.run_sync(lambda sync_conn: inspect(sync_conn).get_table_names())
    assert EXPECTED_TABLES.issubset(set(table_names))


@pytest.mark.asyncio
async def test_pgvector_extension_installed(engine):
    async with engine.connect() as conn:
        result = await conn.execute(
            text("SELECT extname FROM pg_extension WHERE extname = 'vector'")
        )
        row = result.fetchone()
    assert row is not None, "pgvector extension not installed"


@pytest.mark.asyncio
async def test_topic_embeddings_has_vector_column(engine):
    async with engine.connect() as conn:
        result = await conn.execute(
            text(
                """
                SELECT column_name, udt_name
                FROM information_schema.columns
                WHERE table_name = 'topic_embeddings' AND column_name = 'embedding'
                """
            )
        )
        row = result.fetchone()
    assert row is not None, "embedding column missing from topic_embeddings"
    assert row[1] == "vector", f"Expected vector type, got {row[1]}"


@pytest.mark.asyncio
async def test_rls_enabled_on_user_scoped_tables(engine):
    async with engine.connect() as conn:
        result = await conn.execute(
            text(
                """
                SELECT tablename
                FROM pg_tables
                WHERE schemaname = 'public'
                  AND rowsecurity = true
                """
            )
        )
        rls_enabled = {row[0] for row in result.fetchall()}
    missing = RLS_TABLES - rls_enabled
    assert not missing, f"RLS not enabled on: {missing}"


@pytest.mark.asyncio
async def test_multi_user_isolation(engine):
    """User A's rows must be invisible to user B via RLS."""
    user_a = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
    user_b = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"

    async with engine.begin() as conn:
        # Insert a user_profile row for user A
        await conn.execute(
            text(
                "INSERT INTO users (id, email, settings) VALUES (:id, :email, '{}') "
                "ON CONFLICT DO NOTHING"
            ),
            {"id": user_a, "email": "a@test.com"},
        )
        await conn.execute(
            text(
                "INSERT INTO user_profile (id, user_id, delegation_patterns) "
                "VALUES (gen_random_uuid(), :user_id, '{}') "
                "ON CONFLICT (user_id) DO NOTHING"
            ),
            {"user_id": user_a},
        )

    async with engine.begin() as conn:
        # Drop from superuser to app role so RLS policies are enforced
        await conn.execute(text("SET LOCAL ROLE showup_app"))
        await conn.execute(text(f"SET LOCAL app.current_user_id = '{user_b}'"))
        result = await conn.execute(
            text("SELECT id FROM user_profile WHERE user_id = :uid"), {"uid": user_a}
        )
        rows = result.fetchall()

    assert rows == [], f"RLS leak: user B can see user A's profile ({rows})"
