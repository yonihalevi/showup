# Stage 3: Ingestion Pipeline (fake data)

## Goal
Build the sync runner that pulls from connectors, normalises raw data into the DB schema, and schedules periodic syncs. Uses FakeGmailConnector — no real Google API yet.

## Checklist
- [x] `NormalizedMessage` dataclass (matches messages table schema)
- [x] `NormalizedEvent` dataclass (matches events table schema)
- [x] Normalizer: raw connector output → NormalizedMessage / NormalizedEvent
- [x] Migration 002: unique constraints on `messages(user_id, connector_type, external_id)`, `events(user_id, connector_type, external_id)`, `sync_state(user_id, connector_type)` — required for idempotent upserts
- [x] Abstract `connector_type` property added to `BaseConnector`; `FakeGmailConnector` returns `"gmail"`, `FakeCalendarConnector` returns `"google_calendar"`
- [x] Sync runner:
  - Reads last cursor from `sync_state` (defaults to epoch if absent)
  - Calls `connector.fetch(since=cursor)`
  - Normalises items via `normalize()`
  - Writes to `messages` / `events` tables (upsert via `ON CONFLICT DO NOTHING RETURNING id`)
  - Updates `sync_state.cursor` after each successful sync
  - Returns `SyncResult(connector_type, messages_written, events_written, cursor_updated)`
- [x] Connector registry (`showup/connectors/registry.py`) — maps connector_type → connector class
- [x] APScheduler setup (in-memory job store — Redis abstracted for Stage 15):
  - Sync job per user, 15-min polling interval (`register_sync_jobs`)
  - Module-level `scheduler` singleton started/stopped by FastAPI lifespan
- [x] Unit tests:
  - Normalizer maps all fields correctly (RawMessage → NormalizedMessage, RawEvent → NormalizedEvent)
  - Optional fields (thread_id, subject, title, description) preserved as None
  - `connector_type` comes from `item.source`, not hard-coded
  - Normalize is pure/deterministic (same input → same output)
- [x] Integration tests:
  - Fixture messages from FakeGmailConnector land in DB correctly
  - Fixture events from FakeCalendarConnector land in DB correctly
  - Re-sync of same fixture writes 0 new rows (idempotent)
  - `sync_state.cursor` written after sync
  - Multi-user isolation: user A's sync does not affect user B's messages (RLS enforced)

## Design decisions made during implementation
- `RETURNING id` in upsert SQL: `ON CONFLICT DO NOTHING RETURNING id` returns a row only on actual insert (not on skip). This gives accurate `messages_written` / `events_written` counts.
- `run_sync()` receives a session already in a transaction — caller is responsible for transaction and RLS setup. This keeps run_sync composable and testable.
- Docker `showup` user is a PostgreSQL superuser (created via `POSTGRES_USER`), so it bypasses RLS even with `FORCE ROW LEVEL SECURITY`. Integration tests issue `SET LOCAL ROLE showup_app` to downgrade to the app role before using the session. This mirrors production (FastAPI connects as `showup_app`).
- `join_transaction_mode="create_savepoint"` on the test session allows rollback after each integration test without dropping schema.

## Key Files
- `showup/connectors/base.py` — added abstract `connector_type` property
- `showup/connectors/normalizer.py` — raw → NormalizedMessage/Event
- `showup/connectors/sync_runner.py` — orchestrates fetch + normalise + write
- `showup/connectors/registry.py` — connector type registry
- `showup/connectors/stubs/fake_gmail.py` — added `connector_type = "gmail"`
- `showup/connectors/stubs/fake_calendar.py` — added `connector_type = "google_calendar"`
- `showup/scheduler/jobs.py` — APScheduler job definitions
- `showup/scheduler/setup.py` — scheduler init + `register_sync_jobs`
- `alembic/versions/002_add_ingestion_constraints.py` — unique constraints for upserts
- `tests/unit/test_normalizer.py` — normalizer field mapping + purity tests
- `tests/integration/test_ingestion.py` — DB write, idempotency, cursor, RLS isolation

## Notes
- Upsert key for messages: `(user_id, connector_type, external_id)` — prevents duplicates on re-sync
- `sync_state.cursor` stores ISO datetime string — passed as `since` on next poll
- `body_full` is always NULL at ingestion — only ContextGraph fetches full bodies (later stage)
- APScheduler uses in-memory job store now; Stage 15 swaps to Redis
- Fake connectors ignore the `since` parameter — always return fixture data; upsert handles idempotency
