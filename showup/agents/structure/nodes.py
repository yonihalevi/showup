"""StructureGraph node functions and state definition.

Each node receives the full StructureState and returns a partial update dict
(only the keys it writes). LangGraph merges these updates after each node.

Node execution order:
    reconstruct_threads → assign_topics → upsert_contacts → store_body_previews
"""

import uuid
from typing import TypedDict

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from showup.agents.structure.contact_service import upsert_contact
from showup.agents.structure.fake_llms import FakeStructureLLM
from showup.agents.structure.topic_service import find_or_create_topic
from showup.connectors.normalizer import NormalizedMessage

# ─── State ────────────────────────────────────────────────────────────────────


class StructureState(TypedDict):
    user_id: str
    new_messages: list[NormalizedMessage]
    threads_updated: list[str]  # unique thread keys touched this run
    topics_assigned: list[str]  # topic UUIDs assigned (one per thread)
    contacts_upserted: list[str]  # contact UUIDs created or updated


# ─── reconstruct_threads ─────────────────────────────────────────────────────


async def reconstruct_threads(state: StructureState, session: AsyncSession) -> dict:
    """Collect the unique thread keys from new_messages.

    Uses thread_id when present; falls back to external_id for threadless
    messages. Full in-reply-to chain reconstruction is out of scope for Stage 4.
    """
    seen: set[str] = set()
    for msg in state["new_messages"]:
        seen.add(msg.thread_id or msg.external_id)
    return {"threads_updated": sorted(seen)}


# ─── assign_topics ────────────────────────────────────────────────────────────


async def assign_topics(
    state: StructureState, session: AsyncSession, llm: FakeStructureLLM
) -> dict:
    """Assign a topic to each thread and link messages in message_topics.

    Each thread gets one LLM call → one topic label. The topic service
    deduplicates by normalised label so "Re: Q3 budget" and "Q3 Budget Review"
    resolve to the same topic row.
    """
    user_id = state["user_id"]
    topics_assigned: list[str] = []

    # Group messages by thread_id (or external_id for threadless messages)
    threads: dict[str, list[NormalizedMessage]] = {}
    for msg in state["new_messages"]:
        key = msg.thread_id or msg.external_id
        threads.setdefault(key, []).append(msg)

    for thread_messages in threads.values():
        decision = await llm.decide(thread_messages)

        topic_id = await find_or_create_topic(session, user_id, decision.topic_label)
        topic_id_str = str(topic_id)
        if topic_id_str not in topics_assigned:
            topics_assigned.append(topic_id_str)

        # Link each message in this thread to the topic
        for msg in thread_messages:
            msg_row = (
                await session.execute(
                    text(
                        "SELECT id FROM messages "
                        "WHERE user_id = :uid AND external_id = :eid LIMIT 1"
                    ),
                    {"uid": user_id, "eid": msg.external_id},
                )
            ).fetchone()
            if msg_row:
                await session.execute(
                    text(
                        """
                        INSERT INTO message_topics (id, message_id, topic_id)
                        VALUES (:id, :message_id, :topic_id)
                        ON CONFLICT (message_id, topic_id) DO NOTHING
                        """
                    ),
                    {
                        "id": str(uuid.uuid4()),
                        "message_id": str(msg_row[0]),
                        "topic_id": topic_id_str,
                    },
                )

    return {"topics_assigned": topics_assigned}


# ─── upsert_contacts ─────────────────────────────────────────────────────────


async def upsert_contacts(state: StructureState, session: AsyncSession) -> dict:
    """Create or update a contact for each unique sender in new_messages."""
    user_id = state["user_id"]
    contacts_upserted: list[str] = []
    seen_emails: set[str] = set()

    for msg in state["new_messages"]:
        if msg.sender_email in seen_emails:
            continue
        seen_emails.add(msg.sender_email)
        contact_id = await upsert_contact(session, user_id, msg.sender_email)
        contacts_upserted.append(str(contact_id))

    return {"contacts_upserted": contacts_upserted}


# ─── store_body_previews ─────────────────────────────────────────────────────


async def store_body_previews(state: StructureState, session: AsyncSession) -> dict:
    """Verify body_preview is present for all new messages.

    body_preview is written during ingestion (Stage 3 sync_runner). This node
    is a no-op in Stage 4; it becomes meaningful in Stage 6 when ContextGraph
    fetches body_full for actionable topics.
    """
    return {}
