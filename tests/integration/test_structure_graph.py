"""Integration tests: StructureGraph organises ingested messages into threads + topics.

Test flow for each scenario:
  1. Sync fixture messages via FakeGmailConnector → messages land in DB.
  2. Build NormalizedMessage list from fixture data (mirrors sync_runner output).
  3. Invoke StructureGraph with FakeStructureLLM.
  4. Assert: topics created with correct labels, messages linked, contacts upserted,
     body_previews present, RLS isolation between users.

Run with -s to see per-step trace output.
"""

import json
import os
from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from showup.agents.structure.fake_llms import FakeStructureLLM
from showup.agents.structure.graph import build_structure_graph
from showup.agents.structure.nodes import StructureState
from showup.connectors.normalizer import NormalizedMessage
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


def messages_from_fixture(fixture: dict, user_id: str) -> list[NormalizedMessage]:
    """Build NormalizedMessage objects from fixture input_messages."""
    return [
        NormalizedMessage(
            user_id=user_id,
            connector_type="gmail",
            external_id=m["external_id"],
            thread_id=m.get("thread_id"),
            sender_email=m["sender_email"],
            subject=m.get("subject"),
            body_preview=m.get("body_preview", ""),
            received_at=datetime.fromisoformat(m["received_at"].replace("Z", "+00:00")),
        )
        for m in fixture["input_messages"]
    ]


@pytest.fixture
async def db() -> AsyncSession:
    """Function-scoped session with isolated transaction that rolls back after test.

    Creates its own engine per test to avoid cross-loop asyncpg issues.
    Switches to showup_app role so RLS policies are enforced.
    """
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    try:
        async with engine.connect() as conn:
            await conn.execute(text("BEGIN"))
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


async def _run_scenario(db: AsyncSession, scenario: str, user_id: str) -> dict:
    """Sync messages + run StructureGraph for *scenario*. Returns final state."""
    fixture = load_fixture(scenario)

    async with rls_context(db, user_id):
        await run_sync(db, user_id, FakeGmailConnector(scenario))

    messages = messages_from_fixture(fixture, user_id)
    llm = FakeStructureLLM(scenario)
    graph = build_structure_graph(db, llm)

    async with rls_context(db, user_id):
        result = await graph.ainvoke(
            StructureState(
                user_id=user_id,
                new_messages=messages,
                threads_updated=[],
                topics_assigned=[],
                contacts_upserted=[],
            )
        )
    return result


# ─── Topic creation ───────────────────────────────────────────────────────────


async def test_structure_graph__needs_reply__topic_created(db: AsyncSession):
    """[FLOW] needs_reply → one topic created with the label from LLM decision."""
    fixture = load_fixture("needs_reply")
    expected_label = fixture["expected_llm_decisions"]["topic_label"]

    result = await _run_scenario(db, "needs_reply", USER_A)

    print(f"\n  → topics_assigned: {result['topics_assigned']}")
    assert len(result["topics_assigned"]) == 1

    async with rls_context(db, USER_A):
        rows = (
            await db.execute(
                text("SELECT label FROM topics WHERE user_id = :uid"),
                {"uid": USER_A},
            )
        ).fetchall()

    assert len(rows) == 1
    assert rows[0][0] == expected_label
    print(f"  → topic label: '{rows[0][0]}' ✓")


async def test_structure_graph__needs_reply__message_linked_to_topic(db: AsyncSession):
    """[FLOW] needs_reply → the synced message is linked in message_topics."""
    await _run_scenario(db, "needs_reply", USER_A)

    async with rls_context(db, USER_A):
        count = (
            await db.execute(
                text(
                    """
                    SELECT COUNT(*)
                    FROM message_topics mt
                    JOIN messages m ON m.id = mt.message_id
                    WHERE m.user_id = :uid
                    """
                ),
                {"uid": USER_A},
            )
        ).scalar()

    print(f"\n  → message_topics rows: {count}")
    assert count == 1


async def test_structure_graph__needs_reply__threads_updated(db: AsyncSession):
    """[FLOW] needs_reply → threads_updated contains the thread_id from the fixture."""
    fixture = load_fixture("needs_reply")
    expected_thread = fixture["input_messages"][0]["thread_id"]

    result = await _run_scenario(db, "needs_reply", USER_A)

    print(f"\n  → threads_updated: {result['threads_updated']}")
    assert expected_thread in result["threads_updated"]


# ─── Topic deduplication ─────────────────────────────────────────────────────


async def test_structure_graph__topic_deduplication__two_messages_one_topic(
    db: AsyncSession,
):
    """[FLOW] topic_deduplication → 2 messages in the same thread → 1 topic, 2 links."""
    fixture = load_fixture("topic_deduplication")
    await _run_scenario(db, "topic_deduplication", USER_A)

    async with rls_context(db, USER_A):
        topic_count = (
            await db.execute(
                text("SELECT COUNT(*) FROM topics WHERE user_id = :uid"),
                {"uid": USER_A},
            )
        ).scalar()
        mt_count = (
            await db.execute(
                text(
                    """
                    SELECT COUNT(*)
                    FROM message_topics mt
                    JOIN messages m ON m.id = mt.message_id
                    WHERE m.user_id = :uid
                    """
                ),
                {"uid": USER_A},
            )
        ).scalar()

    expected_messages = fixture["expected_db_state"].get("messages_in_topic", 2)
    print(f"\n  → topics: {topic_count}, message_topics: {mt_count}")
    assert topic_count == 1, f"2 messages in same thread → 1 topic, got {topic_count}"
    assert mt_count == expected_messages


# ─── Contacts ────────────────────────────────────────────────────────────────


async def test_structure_graph__contacts_upserted(db: AsyncSession):
    """[FLOW] needs_summary → 3 unique senders → 3 contacts created in DB."""
    fixture = load_fixture("needs_summary")
    result = await _run_scenario(db, "needs_summary", USER_A)

    unique_senders = {m["sender_email"] for m in fixture["input_messages"]}

    async with rls_context(db, USER_A):
        contact_count = (
            await db.execute(
                text("SELECT COUNT(*) FROM contacts WHERE user_id = :uid"),
                {"uid": USER_A},
            )
        ).scalar()

    print(f"\n  → contacts: {contact_count} (unique senders: {len(unique_senders)})")
    assert contact_count == len(unique_senders)
    assert len(result["contacts_upserted"]) == len(unique_senders)


# ─── Body previews ───────────────────────────────────────────────────────────


async def test_structure_graph__body_previews_present(db: AsyncSession):
    """[FLOW] After sync + structure, body_preview is non-NULL for all messages."""
    await _run_scenario(db, "needs_reply", USER_A)

    async with rls_context(db, USER_A):
        nulls = (
            await db.execute(
                text("SELECT COUNT(*) FROM messages WHERE user_id = :uid AND body_preview IS NULL"),
                {"uid": USER_A},
            )
        ).scalar()

    print(f"\n  → messages with NULL body_preview: {nulls}")
    assert nulls == 0


# ─── Multi-user isolation ─────────────────────────────────────────────────────


async def test_structure_graph__multi_user_isolation(db: AsyncSession):
    """[FLOW] user_a and user_b each see only their own topics (RLS enforced)."""
    # user_a: needs_reply → topic "Q3 Budget Review"
    fixture_a = load_fixture("needs_reply")
    async with rls_context(db, USER_A):
        await run_sync(db, USER_A, FakeGmailConnector("needs_reply"))
    graph_a = build_structure_graph(db, FakeStructureLLM("needs_reply"))
    async with rls_context(db, USER_A):
        await graph_a.ainvoke(
            StructureState(
                user_id=USER_A,
                new_messages=messages_from_fixture(fixture_a, USER_A),
                threads_updated=[],
                topics_assigned=[],
                contacts_upserted=[],
            )
        )

    # user_b: fyi → topic "Company Updates"
    fixture_b = load_fixture("fyi")
    async with rls_context(db, USER_B):
        await run_sync(db, USER_B, FakeGmailConnector("fyi"))
    graph_b = build_structure_graph(db, FakeStructureLLM("fyi"))
    async with rls_context(db, USER_B):
        await graph_b.ainvoke(
            StructureState(
                user_id=USER_B,
                new_messages=messages_from_fixture(fixture_b, USER_B),
                threads_updated=[],
                topics_assigned=[],
                contacts_upserted=[],
            )
        )

    # user_b querying for user_a's topics must return 0 rows (RLS)
    async with rls_context(db, USER_B):
        a_topics_via_b = (
            await db.execute(
                text("SELECT COUNT(*) FROM topics WHERE user_id = :uid"),
                {"uid": USER_A},
            )
        ).scalar()

    print(f"\n  → user_b sees {a_topics_via_b} of user_a's topics (expected 0)")
    assert a_topics_via_b == 0, f"RLS leak: user_b sees {a_topics_via_b} of user_a's topics"

    # Each user sees exactly their own topic
    async with rls_context(db, USER_A):
        a_label = (
            await db.execute(
                text("SELECT label FROM topics WHERE user_id = :uid"),
                {"uid": USER_A},
            )
        ).scalar()
    async with rls_context(db, USER_B):
        b_label = (
            await db.execute(
                text("SELECT label FROM topics WHERE user_id = :uid"),
                {"uid": USER_B},
            )
        ).scalar()

    print(f"  → user_a: '{a_label}', user_b: '{b_label}'")
    assert a_label is not None
    assert b_label is not None
    assert a_label != b_label
    print("  → RLS isolation enforced ✓")
