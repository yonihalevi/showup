"""Topic retrieval service — semantic search over a user's topic embeddings.

Uses pgvector cosine similarity (<=> operator) to find the top-k topics
closest to a query string.

Stage 5: query embeddings are random stubs (same as stored embeddings).
Similarity results are meaningless until Stage 9 replaces the stub with
real text-embedding-3-small vectors. The plumbing — index usage, RLS,
result shape — is what's being verified here.
"""

import uuid
from dataclasses import dataclass, field

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from showup.agents.shared.embedding_service import _random_vector, _vector_to_pg


@dataclass
class TopicResult:
    topic_id: uuid.UUID
    label: str
    summary: str | None
    open_items: list[str] = field(default_factory=list)
    distance: float = 0.0


async def find_similar_topics(
    session: AsyncSession,
    user_id: str,
    query: str,
    top_k: int = 5,
) -> list[TopicResult]:
    """Return the *top_k* topics most similar to *query*.

    Results are ordered by cosine distance (ascending — closest first).
    """
    query_vec = _vector_to_pg(_random_vector())

    rows = await session.execute(
        text(
            """
            SELECT
                t.id     AS topic_id,
                t.label,
                ts.summary,
                COALESCE(ts.open_items, '{}') AS open_items,
                te.embedding <=> CAST(:qvec AS vector) AS distance
            FROM topics t
            JOIN topic_embeddings te ON te.topic_id = t.id
            LEFT JOIN topic_state ts ON ts.topic_id = t.id
            WHERE t.user_id = :uid
            ORDER BY distance ASC
            LIMIT :top_k
            """
        ),
        {"qvec": query_vec, "uid": user_id, "top_k": top_k},
    )
    return [
        TopicResult(
            topic_id=row.topic_id,
            label=row.label,
            summary=row.summary,
            open_items=list(row.open_items),
            distance=float(row.distance),
        )
        for row in rows
    ]
