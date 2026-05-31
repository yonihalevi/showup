"""Integration tests: StructureGraph with real LLMs (Gemini / Ollama).

Tests are parametrized over both backends. Each backend skips automatically
when its required env vars are not set:

    gemini: GEMINI_API_KEY
    ollama: OLLAMA_API_KEY  (cloud) or OLLAMA_HOST pointing at a remote instance

Run a specific backend:
    GEMINI_API_KEY=... pytest tests/integration/test_structure_graph_real_llm.py
    OLLAMA_API_KEY=... OLLAMA_HOST=https://ollama.com pytest ...

Assertions are intentionally looser than the fake LLM tests:
    - action_category  exact match  (clear-cut scenarios should be unambiguous)
    - topic_label      non-empty string  (wording may differ from fixture)
    - urgency_score    valid range 1–10 and directionally correct
"""

import json
import os
from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from showup.agents.structure.graph import build_structure_graph
from showup.agents.structure.nodes import StructureState
from showup.agents.structure.real_llms import GeminiStructureLLM, OllamaStructureLLM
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

ACTION_CATEGORIES = {"needs_reply", "needs_summary", "needs_delegation", "fyi"}


# ─── Helpers ─────────────────────────────────────────────────────────────────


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


# ─── Fixtures ────────────────────────────────────────────────────────────────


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


def _configured_backends() -> list[str]:
    backends = []
    if os.environ.get("GEMINI_API_KEY") and os.environ.get("GEMINI_MODEL"):
        backends.append("gemini")
    if (
        os.environ.get("OLLAMA_API_KEY")
        and os.environ.get("OLLAMA_MODEL")
        and os.environ.get("OLLAMA_HOST")
    ):
        backends.append("ollama")
    return backends or ["_none"]


@pytest.fixture(params=_configured_backends())
def real_llm(request):
    """Parametrized fixture — one instance per backend configured in .env."""
    if request.param == "_none":
        pytest.skip("no real LLM backends configured")
    if request.param == "gemini":
        return GeminiStructureLLM()
    if request.param == "ollama":
        return OllamaStructureLLM()


# ─── LLM unit: decide() returns a valid StructureDecision ────────────────────


async def test_real_llm__decide__returns_valid_decision(real_llm):
    """[LLM] decide() returns a StructureDecision with valid fields — no graph involved."""
    fixture = load_fixture("needs_reply")
    messages = messages_from_fixture(fixture, USER_A)

    decision = await real_llm.decide(messages)

    print(f"\n  → [{type(real_llm).__name__}] decision: {decision}")
    assert decision.topic_label, "topic_label must be non-empty"
    assert decision.action_category in ACTION_CATEGORIES, (
        f"action_category {decision.action_category!r} not in {ACTION_CATEGORIES}"
    )
    assert 1 <= decision.urgency_score <= 10, (
        f"urgency_score {decision.urgency_score} out of range 1–10"
    )


# ─── Graph integration: fixture scenarios end-to-end ────────────────────────


@pytest.mark.parametrize(
    "scenario,expected_category,expect_high_urgency",
    [
        ("needs_reply", "needs_reply", True),
        ("fyi", "fyi", False),
    ],
)
async def test_real_llm__graph__action_category_and_urgency(
    real_llm, db, scenario, expected_category, expect_high_urgency
):
    """[GRAPH] Real LLM classifies clear-cut scenarios correctly end-to-end."""
    fixture = load_fixture(scenario)
    messages = messages_from_fixture(fixture, USER_A)

    async with rls_context(db, USER_A):
        await run_sync(db, USER_A, FakeGmailConnector(scenario))

    graph = build_structure_graph(db, real_llm)
    async with rls_context(db, USER_A):
        result = await graph.ainvoke(
            StructureState(
                user_id=USER_A,
                new_messages=messages,
                threads_updated=[],
                topics_assigned=[],
                contacts_upserted=[],
            )
        )

    # Topic created in DB
    async with rls_context(db, USER_A):
        topic_label = (
            await db.execute(
                text("SELECT label FROM topics WHERE user_id = :uid LIMIT 1"),
                {"uid": USER_A},
            )
        ).scalar()

    print(
        f"\n  → [{type(real_llm).__name__}][{scenario}]"
        f" topic='{topic_label}' topics_assigned={result['topics_assigned']}"
    )
    assert len(result["topics_assigned"]) >= 1
    assert topic_label, "topic label must be non-empty"

    # Verify the LLM decision directly by calling decide() again on the same messages
    # (graph doesn't expose the decision in state, so we re-call for assertion)
    decision = await real_llm.decide(messages)
    print(f"  → decision: category={decision.action_category} urgency={decision.urgency_score}")
    assert decision.action_category == expected_category, (
        f"Expected {expected_category!r}, got {decision.action_category!r}"
    )
    is_high = decision.urgency_score >= 5
    assert is_high == expect_high_urgency, (
        f"Urgency {decision.urgency_score} — expected high={expect_high_urgency}"
    )


async def test_real_llm__graph__topic_deduplication(real_llm, db):
    """[GRAPH] Two messages in the same thread → one topic in DB."""
    fixture = load_fixture("topic_deduplication")
    messages = messages_from_fixture(fixture, USER_A)

    async with rls_context(db, USER_A):
        await run_sync(db, USER_A, FakeGmailConnector("topic_deduplication"))

    graph = build_structure_graph(db, real_llm)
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

    print(f"\n  → [{type(real_llm).__name__}] topics={topic_count}, message_topics={mt_count}")
    assert topic_count == 1, f"2 messages in same thread → 1 topic, got {topic_count}"
    assert mt_count == 2
