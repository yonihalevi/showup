"""Topic service — find or create a topic for a normalised label.

Deduplication strategy:
  1. Exact match on normalised label — fast, zero cost.
  2. Vector similarity search — deferred to Stage 9 when real embeddings replace
     the random stub. Random vectors produce meaningless distances and would
     cause false matches, so this path is skipped here.
  3. Insert new topic + embedding if no match found.
"""

import re
import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from showup.agents.shared.embedding_service import embed_topic

_PREFIX_RE = re.compile(r"^(re|fwd|fw|aw|sv)\s*:\s*", re.IGNORECASE)


def normalize_label(label: str) -> str:
    """Strip reply/forward prefixes and convert to title case.

    Examples:
        "Re: Q3 budget review"  → "Q3 Budget Review"
        "Fwd: all-hands recap"  → "All-Hands Recap"
        "Q3 Budget Review"      → "Q3 Budget Review"   (idempotent)
    """
    stripped = label.strip()
    while _PREFIX_RE.match(stripped):
        stripped = _PREFIX_RE.sub("", stripped).strip()
    return stripped.title()


async def find_or_create_topic(
    session: AsyncSession,
    user_id: str,
    topic_label: str,
) -> uuid.UUID:
    """Return an existing topic_id or create a new one for *topic_label*.

    The label is normalised before lookup so "Re: Q3 budget review" and
    "Q3 Budget Review" resolve to the same topic.
    """
    normalized = normalize_label(topic_label)

    # 1. Exact match on normalised label
    row = (
        await session.execute(
            text("SELECT id FROM topics WHERE user_id = :uid AND label = :label LIMIT 1"),
            {"uid": user_id, "label": normalized},
        )
    ).fetchone()
    if row:
        return row[0]

    # 2. Vector similarity — deferred to Stage 9 (real embeddings required)

    # 3. Create new topic + embedding
    topic_id = uuid.uuid4()
    await session.execute(
        text("INSERT INTO topics (id, user_id, label) VALUES (:id, :uid, :label)"),
        {"id": str(topic_id), "uid": user_id, "label": normalized},
    )
    await embed_topic(session, topic_id)
    return topic_id
