"""Integration tests: Stage 5 personal context services.

Tests cover:
  - Thread reconstruction: messages returned ordered with contact profiles attached
  - Topic retrieval: similarity search plumbing works end-to-end
  - Contact interaction_count: increments on each upsert call
  - user_profile: seeded with placeholder values on first sync
"""

import json
import os
from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from showup.agents.context.thread_service import get_thread_for_topic
from showup.agents.context.topic_retrieval import find_similar_topics
from showup.agents.context.user_profile_service import get_user_profile, seed_user_profile
from showup.agents.structure.contact_service import upsert_contact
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


def load_fixture(scenario: str) -> dict:
    with open(FIXTURES_DIR / f"{scenario}.json") as f:
        return json.load(f)


def messages_from_fixture(fixture: dict, user_id: str) -> list[NormalizedMessage]:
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


# ─── Thread reconstruction ────────────────────────────────────────────────────


async def test_thread_reconstruction__returns_messages_in_order(db):
    """get_thread_for_topic() returns messages ordered oldest-first."""
    fixture = load_fixture("needs_reply")
    messages = messages_from_fixture(fixture, USER_A)

    async with rls_context(db, USER_A):
        await run_sync(db, USER_A, FakeGmailConnector("needs_reply"))

    graph = build_structure_graph(db, FakeStructureLLM("needs_reply"))
    async with rls_context(db, USER_A):
        await graph.ainvoke(
            StructureState(
                user_id=USER_A,
                new_messages=messages,
                threads_updated=[],
                topics_assigned=[],
                contacts_upserted=[],
            )
        )

    async with rls_context(db, USER_A):
        topic_id = (
            await db.execute(
                text("SELECT id FROM topics WHERE user_id = :uid LIMIT 1"),
                {"uid": USER_A},
            )
        ).scalar()

        thread = await get_thread_for_topic(db, USER_A, str(topic_id))

    print(f"\n  → thread length: {len(thread)}")
    assert len(thread) >= 1
    # Messages ordered oldest-first
    for i in range(len(thread) - 1):
        assert thread[i].received_at <= thread[i + 1].received_at, (
            "messages not in chronological order"
        )


async def test_thread_reconstruction__contact_profile_attached(db):
    """get_thread_for_topic() attaches contact profile to each message."""
    fixture = load_fixture("needs_reply")
    messages = messages_from_fixture(fixture, USER_A)

    async with rls_context(db, USER_A):
        await run_sync(db, USER_A, FakeGmailConnector("needs_reply"))

    graph = build_structure_graph(db, FakeStructureLLM("needs_reply"))
    async with rls_context(db, USER_A):
        await graph.ainvoke(
            StructureState(
                user_id=USER_A,
                new_messages=messages,
                threads_updated=[],
                topics_assigned=[],
                contacts_upserted=[],
            )
        )

    async with rls_context(db, USER_A):
        topic_id = (
            await db.execute(
                text("SELECT id FROM topics WHERE user_id = :uid LIMIT 1"),
                {"uid": USER_A},
            )
        ).scalar()

        thread = await get_thread_for_topic(db, USER_A, str(topic_id))

    for msg in thread:
        print(f"  → {msg.sender_email}: contact_id={msg.contact_id}, priority={msg.priority_level}")
        assert msg.contact_id is not None, f"no contact profile for {msg.sender_email}"
        assert msg.priority_level == 3, "new contacts default to priority_level=3"


# ─── Topic retrieval ─────────────────────────────────────────────────────────


async def test_topic_retrieval__returns_results(db):
    """find_similar_topics() returns results when topics exist (plumbing test)."""
    fixture = load_fixture("needs_reply")
    messages = messages_from_fixture(fixture, USER_A)

    async with rls_context(db, USER_A):
        await run_sync(db, USER_A, FakeGmailConnector("needs_reply"))

    graph = build_structure_graph(db, FakeStructureLLM("needs_reply"))
    async with rls_context(db, USER_A):
        await graph.ainvoke(
            StructureState(
                user_id=USER_A,
                new_messages=messages,
                threads_updated=[],
                topics_assigned=[],
                contacts_upserted=[],
            )
        )

    async with rls_context(db, USER_A):
        results = await find_similar_topics(db, USER_A, "budget review", top_k=5)

    print(f"\n  → retrieved {len(results)} topic(s)")
    for r in results:
        print(f"     label='{r.label}' distance={r.distance:.4f}")

    assert len(results) >= 1
    for r in results:
        assert r.topic_id is not None
        assert r.label
        assert 0.0 <= r.distance <= 2.0, "cosine distance must be in [0, 2]"


async def test_topic_retrieval__respects_user_isolation(db):
    """find_similar_topics() only returns topics belonging to the querying user."""
    fixture = load_fixture("needs_reply")
    messages_a = messages_from_fixture(fixture, USER_A)
    USER_B = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"

    async with rls_context(db, USER_A):
        await run_sync(db, USER_A, FakeGmailConnector("needs_reply"))

    graph = build_structure_graph(db, FakeStructureLLM("needs_reply"))
    async with rls_context(db, USER_A):
        await graph.ainvoke(
            StructureState(
                user_id=USER_A,
                new_messages=messages_a,
                threads_updated=[],
                topics_assigned=[],
                contacts_upserted=[],
            )
        )

    # User B has no topics — should get empty results
    async with rls_context(db, USER_B):
        results = await find_similar_topics(db, USER_B, "budget review", top_k=5)

    print(f"\n  → User B results: {len(results)} (expected 0)")
    assert results == [], "user_b must not see user_a's topics"


# ─── Contact interaction_count ────────────────────────────────────────────────


async def test_contact_interaction_count__increments_across_calls(db):
    """upsert_contact() increments interaction_count on each subsequent call."""
    email = "sender@example.com"

    async with rls_context(db, USER_A):
        await upsert_contact(db, USER_A, email)  # creates with count=1
        await upsert_contact(db, USER_A, email)  # increments to 2
        await upsert_contact(db, USER_A, email)  # increments to 3

        count = (
            await db.execute(
                text(
                    "SELECT interaction_count FROM contacts "
                    "WHERE user_id = :uid AND email = :email"
                ),
                {"uid": USER_A, "email": email},
            )
        ).scalar()

    print(f"\n  → interaction_count after 3 calls: {count}")
    assert count == 3


async def test_contact_interaction_count__last_interaction_at_updated(db):
    """upsert_contact() sets last_interaction_at on each call."""
    email = "sender@example.com"

    async with rls_context(db, USER_A):
        await upsert_contact(db, USER_A, email)
        await upsert_contact(db, USER_A, email)

        last_at = (
            await db.execute(
                text(
                    "SELECT last_interaction_at FROM contacts "
                    "WHERE user_id = :uid AND email = :email"
                ),
                {"uid": USER_A, "email": email},
            )
        ).scalar()

    print(f"\n  → last_interaction_at: {last_at}")
    assert last_at is not None, "last_interaction_at must be set after upsert"


# ─── user_profile seeding ─────────────────────────────────────────────────────


async def test_user_profile__seeded_on_first_sync(db):
    """run_sync() seeds a blank user_profile row for the user."""
    async with rls_context(db, USER_A):
        await run_sync(db, USER_A, FakeGmailConnector("needs_reply"))
        profile = await get_user_profile(db, USER_A)

    print(f"\n  → profile: {profile}")
    assert profile is not None, "user_profile must exist after first sync"
    assert profile.communication_style is None
    assert profile.role_description is None
    assert profile.delegation_patterns == {}


async def test_user_profile__seed_is_idempotent(db):
    """seed_user_profile() called twice does not create duplicate rows."""
    async with rls_context(db, USER_A):
        await seed_user_profile(db, USER_A)
        await seed_user_profile(db, USER_A)

        count = (
            await db.execute(
                text("SELECT COUNT(*) FROM user_profile WHERE user_id = :uid"),
                {"uid": USER_A},
            )
        ).scalar()

    print(f"\n  → user_profile rows: {count}")
    assert count == 1, "must have exactly one user_profile row"
