"""Topic embedding service — generates vector(1536) for a topic label.

Stage 4: stub returns a random Gaussian vector; real text-embedding-3-small
is introduced in Stage 9 by replacing _random_vector with an API call.
"""

import random
import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

EMBEDDING_DIM = 1536
_MODEL = "stub-random"


def _random_vector() -> list[float]:
    """Generate a random Gaussian vector of dimension 1536."""
    return [random.gauss(0, 1) for _ in range(EMBEDDING_DIM)]


def _vector_to_pg(v: list[float]) -> str:
    """Format a float list as a PostgreSQL vector literal."""
    return "[" + ",".join(f"{x:.8f}" for x in v) + "]"


async def embed_topic(session: AsyncSession, topic_id: uuid.UUID) -> None:
    """Generate and persist an embedding for *topic_id*.

    Uses ON CONFLICT DO NOTHING so calling this for an already-embedded topic
    is safe — the existing embedding is preserved.
    """
    vector_literal = _vector_to_pg(_random_vector())
    await session.execute(
        text(
            """
            INSERT INTO topic_embeddings (id, topic_id, embedding, model)
            VALUES (:id, :topic_id, CAST(:embedding AS vector), :model)
            ON CONFLICT (topic_id) DO NOTHING
            """
        ),
        {
            "id": str(uuid.uuid4()),
            "topic_id": str(topic_id),
            "embedding": vector_literal,
            "model": _MODEL,
        },
    )
