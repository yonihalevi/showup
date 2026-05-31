"""Sync runner: orchestrates fetch → normalise → write for a single connector.

The caller is responsible for:
  1. Opening a transaction
  2. Setting the RLS context via rls_context()
  3. Passing the session to run_sync()

run_sync() is intentionally stateless — it does not open sessions or manage
transactions so it can be composed into larger units of work.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from showup.agents.context.user_profile_service import seed_user_profile
from showup.connectors.base import BaseConnector
from showup.connectors.normalizer import NormalizedEvent, NormalizedMessage, normalize


@dataclass
class SyncResult:
    connector_type: str
    messages_written: int
    events_written: int
    cursor_updated: bool


async def run_sync(
    session: AsyncSession,
    user_id: str,
    connector: BaseConnector,
) -> SyncResult:
    """Pull from *connector*, normalise, and write to the DB.

    Assumes:
    - The session is inside an active transaction.
    - RLS context has already been set for *user_id*.

    Returns a SyncResult summarising what was written.
    """
    await seed_user_profile(session, user_id)
    since = await _get_cursor(session, user_id, connector.connector_type)

    items = await connector.fetch(since=since)

    messages_written = 0
    events_written = 0

    for item in items:
        normalized = normalize(item, user_id=user_id)
        if isinstance(normalized, NormalizedMessage):
            inserted = await _upsert_message(session, normalized)
            if inserted:
                messages_written += 1
        elif isinstance(normalized, NormalizedEvent):
            inserted = await _upsert_event(session, normalized)
            if inserted:
                events_written += 1

    new_cursor = datetime.now(UTC).isoformat()
    await _set_cursor(session, user_id, connector.connector_type, new_cursor)

    return SyncResult(
        connector_type=connector.connector_type,
        messages_written=messages_written,
        events_written=events_written,
        cursor_updated=True,
    )


# ─── Cursor management ────────────────────────────────────────────────────────


async def _get_cursor(session: AsyncSession, user_id: str, connector_type: str) -> datetime:
    """Return the last-sync cursor, or the epoch if no cursor exists yet."""
    result = await session.execute(
        text(
            "SELECT cursor FROM sync_state "
            "WHERE user_id = :user_id AND connector_type = :connector_type"
        ),
        {"user_id": user_id, "connector_type": connector_type},
    )
    row = result.fetchone()
    if row and row[0]:
        return datetime.fromisoformat(row[0])
    return datetime.fromtimestamp(0, tz=UTC)


async def _set_cursor(
    session: AsyncSession, user_id: str, connector_type: str, cursor: str
) -> None:
    """Upsert the cursor for (user_id, connector_type)."""
    await session.execute(
        text(
            """
            INSERT INTO sync_state (id, user_id, connector_type, cursor)
            VALUES (gen_random_uuid(), :user_id, :connector_type, :cursor)
            ON CONFLICT (user_id, connector_type)
            DO UPDATE SET cursor = EXCLUDED.cursor
            """
        ),
        {"user_id": user_id, "connector_type": connector_type, "cursor": cursor},
    )


# ─── Upsert helpers ───────────────────────────────────────────────────────────


async def _upsert_message(session: AsyncSession, msg: NormalizedMessage) -> bool:
    """Insert a message row; skip silently if it already exists.

    Returns True if a new row was inserted, False if skipped (duplicate).
    """
    result = await session.execute(
        text(
            """
            INSERT INTO messages (
                id, user_id, connector_type, external_id,
                thread_id, sender_email, subject, body_preview, received_at
            ) VALUES (
                gen_random_uuid(), :user_id, :connector_type, :external_id,
                :thread_id, :sender_email, :subject, :body_preview, :received_at
            )
            ON CONFLICT (user_id, connector_type, external_id) DO NOTHING
            RETURNING id
            """
        ),
        {
            "user_id": msg.user_id,
            "connector_type": msg.connector_type,
            "external_id": msg.external_id,
            "thread_id": msg.thread_id,
            "sender_email": msg.sender_email,
            "subject": msg.subject,
            "body_preview": msg.body_preview,
            "received_at": msg.received_at,
        },
    )
    return result.fetchone() is not None


async def _upsert_event(session: AsyncSession, evt: NormalizedEvent) -> bool:
    """Insert an event row; skip silently if it already exists.

    Returns True if a new row was inserted, False if skipped (duplicate).
    """
    result = await session.execute(
        text(
            """
            INSERT INTO events (
                id, user_id, connector_type, external_id,
                title, description, start_time, end_time, attendees
            ) VALUES (
                gen_random_uuid(), :user_id, :connector_type, :external_id,
                :title, :description, :start_time, :end_time, :attendees
            )
            ON CONFLICT (user_id, connector_type, external_id) DO NOTHING
            RETURNING id
            """
        ),
        {
            "user_id": evt.user_id,
            "connector_type": evt.connector_type,
            "external_id": evt.external_id,
            "title": evt.title,
            "description": evt.description,
            "start_time": evt.start_time,
            "end_time": evt.end_time,
            "attendees": evt.attendees,
        },
    )
    return result.fetchone() is not None
