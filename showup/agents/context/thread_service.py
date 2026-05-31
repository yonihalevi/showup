"""Thread reconstruction service — rebuild a message thread enriched with contact profiles.

Used by ContextGraph to build full context for a topic before summarisation.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass
class ThreadMessage:
    message_id: uuid.UUID
    external_id: str
    thread_id: str | None
    sender_email: str
    subject: str | None
    body_preview: str | None
    received_at: datetime
    # Contact profile (None if sender has no contact record yet)
    contact_id: uuid.UUID | None
    display_name: str | None
    priority_level: int | None
    relationship: str | None
    interaction_count: int | None


async def get_thread_for_topic(
    session: AsyncSession,
    user_id: str,
    topic_id: str,
) -> list[ThreadMessage]:
    """Return all messages linked to *topic_id*, ordered oldest-first.

    Each message is enriched with the sender's contact profile when one exists.
    """
    rows = await session.execute(
        text(
            """
            SELECT
                m.id              AS message_id,
                m.external_id,
                m.thread_id,
                m.sender_email,
                m.subject,
                m.body_preview,
                m.received_at,
                c.id              AS contact_id,
                c.display_name,
                c.priority_level,
                c.relationship,
                c.interaction_count
            FROM messages m
            JOIN message_topics mt ON mt.message_id = m.id
            LEFT JOIN contacts c
                   ON c.email = m.sender_email
                  AND c.user_id = m.user_id
            WHERE m.user_id = :uid
              AND mt.topic_id = :topic_id
            ORDER BY m.received_at ASC
            """
        ),
        {"uid": user_id, "topic_id": topic_id},
    )
    return [
        ThreadMessage(
            message_id=row.message_id,
            external_id=row.external_id,
            thread_id=row.thread_id,
            sender_email=row.sender_email,
            subject=row.subject,
            body_preview=row.body_preview,
            received_at=row.received_at,
            contact_id=row.contact_id,
            display_name=row.display_name,
            priority_level=row.priority_level,
            relationship=row.relationship,
            interaction_count=row.interaction_count,
        )
        for row in rows
    ]
