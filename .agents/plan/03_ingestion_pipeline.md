# Stage 3: Ingestion Pipeline (fake data)

## Goal
Build the sync runner that pulls from connectors, normalises raw data into the DB schema, and schedules periodic syncs. Uses FakeGmailConnector — no real Google API yet.

## Checklist
- [ ] `NormalizedMessage` dataclass (matches messages table schema)
- [ ] `NormalizedEvent` dataclass (matches events table schema)
- [ ] Normalizer: raw connector output → NormalizedMessage / NormalizedEvent
- [ ] Sync runner:
  - Calls `FakeGmailConnector.fetch_messages(since=last_cursor)`
  - Normalises messages
  - Writes to `messages` table (upsert on external_id, idempotent)
  - Updates `sync_state.cursor` after each successful sync
- [ ] Connector registry (`showup/connectors/registry.py`) — maps connector_type → connector class
- [ ] APScheduler setup (in-memory job store — Redis abstracted for Stage 15):
  - Sync job per user, 15-min polling interval
  - Job registered at user onboarding
- [ ] Unit tests:
  - Normalizer maps all fields correctly
  - Re-sync of same messages produces no duplicates (idempotent upsert)
- [ ] Integration tests:
  - Fixture messages from FakeGmailConnector land in DB correctly
  - Multi-user isolation: user A's sync does not affect user B's messages

## Key Files
- `showup/connectors/normalizer.py` — raw → NormalizedMessage/Event
- `showup/connectors/sync_runner.py` — orchestrates fetch + normalise + write
- `showup/connectors/registry.py` — connector type registry
- `showup/scheduler/jobs.py` — APScheduler job definitions
- `showup/scheduler/setup.py` — scheduler init + job registration

## Notes
- Upsert key for messages: `(user_id, connector_type, external_id)` — prevents duplicates on re-sync
- `sync_state.cursor` stores Gmail `historyId` (or equivalent) — passed as `since` on next poll
- APScheduler uses in-memory job store now; Stage 15 swaps to Redis
- body_full is always NULL at ingestion — only ContextGraph fetches full bodies
