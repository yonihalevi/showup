# ShowUp — Build Plan

> Stages are completed sequentially. Each stage is stable and testable before the next begins.
> Elaborated as architecture discussion progresses.

---

## Stage 1: Foundation ✓
- [x] Project scaffold (folder structure, pyproject.toml, Makefile, docker-compose)
- [x] PostgreSQL + pgvector setup
- [x] Alembic migrations (all core tables: users, messages, events, contacts, topics, message_topics, topic_embeddings, topic_state, user_profile, actions, audit_log, connector_credentials, sync_state)
- [x] Row-Level Security policies (all user-scoped tables)
- [x] CI: GitHub Actions — unit tests on every commit, integration tests on every PR

## Stage 2: Interfaces + Fake Implementations ✓
- [x] `BaseConnector` interface — single `fetch(since) → list[RawItem]`, `send`, `refresh_credentials`, `connector_type` (abstract property)
- [x] `RawItem` tagged wrapper — `source` + `kind` + `payload`; graph dispatches by `kind`, not connector type
- [x] `RawMessage` and `RawEvent` payload dataclasses
- [x] `BaseAction` interface — `execute`, `validate`; `ActionResult` dataclass
- [x] `FakeGmailConnector` — returns `RawItem(kind="message")` from fixture JSON; records sent payloads
- [x] `FakeCalendarConnector` — returns `RawItem(kind="event")` from fixture JSON
- [x] `FakeStructureLLM` — fixture lookup keyed by scenario name
- [x] `FakeContextLLM` stub — raises `NotImplementedError("Stage 6")`
- [x] `FakeSessionLLM` stub — raises `NotImplementedError("Stage 7")`
- [x] 8 fixture JSON files (needs_reply, needs_summary, needs_delegation, fyi, topic_deduplication, multi_user_isolation, session_approve, session_skip)
- [x] Unit tests: interface contracts, parametrized connector behaviour, fixture schema validation, LLM stubs

## Stage 3: Ingestion Pipeline (fake data) ✓
- [x] Migration 002: unique constraints on `messages`, `events`, `sync_state` (required for idempotent upserts)
- [x] Normalizer: `RawItem → NormalizedMessage | NormalizedEvent`; `connector_type` from `item.source`
- [x] Sync runner: fetch → normalise → upsert (`ON CONFLICT DO NOTHING RETURNING id`); cursor management
- [x] APScheduler sync jobs (in-memory job store, 15-min polling per user via `register_sync_jobs`)
- [x] Connector registry (`connector_type → connector class`)
- [x] Unit tests: normalizer field mapping + purity
- [x] Integration tests: fixture data lands in DB, idempotency, cursor written, RLS multi-user isolation

## Stage 4: StructureGraph — fake then real LLM
- [x] StructureGraph (LangGraph) — runs after each sync
  - reconstruct_threads
  - assign_topics (via topic service + FakeStructureLLM)
  - upsert_contacts
  - store_body_previews
- [x] Topic service (normalise subject, exact-match deduplication; similarity search deferred to Stage 9)
- [x] Embedding service (random vector(1536) stub — real embeddings in Stage 9)
- [x] Integration test with FakeStructureLLM: fixture inbox → correct threads + topics in DB (7 tests)
- [ ] Swap FakeStructureLLM → real LLM (Claude)
- [ ] Verify real LLM output against fixture expected structure results
- [ ] StructureGraph stable with real LLM before proceeding

## Stage 5: Personal Context Services (on real structured data)
- [ ] Thread reconstruction service (query messages by thread_id, attach contact profiles)
- [ ] Topic retrieval service (semantic search via pgvector)
- [ ] Contact upsert service (create/update contact on new sender)
- [ ] user_profile stub (seeded with placeholder values at onboarding)
- [ ] Verify contact profiles and topic_state tables populated correctly from structured data

## Stage 6: ContextGraph — fake then real LLM
- [ ] FakeContextLLM (hardcoded topic_state updates + action classification decisions)
- [ ] ContextGraph (LangGraph) — runs nightly
  - fetch_recent_messages per topic
  - fetch_full_bodies for active topics (write body_full)
  - update_topic_state (FakeContextLLM: refresh summary + open_items)
  - TriageSubgraph: score_urgency + classify_action (FakeContextLLM)
  - write_proposed_actions to actions table
  - update_contact_priorities
- [ ] Integration tests with FakeContextLLM: fixture scenarios → correct actions proposed, topic_state updated
- [ ] Swap FakeContextLLM → real LLM (Claude)
- [ ] Verify real LLM output against fixture expected context + action results
- [ ] ContextGraph stable with real LLM before proceeding

## Stage 7: SessionGraph — fake then real LLM
- [ ] FakeSessionLLM (hardcoded draft responses keyed by action category)
- [ ] SessionGraph (LangGraph) with human-in-the-loop
  - load_agenda (fetch proposed actions)
  - fetch_thread_context
  - draft_action (FakeSessionLLM)
  - present_to_user (SSE stream)
  - await_approval (LangGraph interrupt)
  - execute_action / mark_skipped
  - session_summary
- [ ] LangGraph checkpointing (PostgresSaver)
- [ ] SSE streaming endpoint
- [ ] Approval POST endpoint wired to graph resume
- [ ] Integration tests with FakeSessionLLM: approve flow, skip flow, mid-session resume
- [ ] Swap FakeSessionLLM → real LLM (Claude)
- [ ] Verify real LLM drafts against fixture expected outputs
- [ ] SessionGraph stable with real LLM before proceeding

## Stage 8: Execution (fake actions)
- [ ] FakeSendEmailAction (logs intent, does not send)
- [ ] FakeCreateEventAction (same)
- [ ] Audit log written on every action state change
- [ ] Integration test: approved action → audit log entry, status = executed

--- full pipeline proven with fake connectors + real LLM on all three graphs above this line ---

## Stage 9: Real Connectors + Auth
- [ ] Supabase Auth setup (Google OAuth2, Gmail + Calendar scopes)
- [ ] OAuth token encryption at rest (Fernet)
- [ ] FastAPI RLS injection dependency (SET LOCAL app.current_user_id per request)
- [ ] GmailConnector (real — delta sync via historyId, body_preview only)
- [ ] CalendarConnector (real — delta sync via syncToken)
- [ ] Stub connectors: Slack, Jira (raise ConnectorNotAvailable)
- [ ] Swap FakeGmailConnector → GmailConnector in sync runner
- [ ] Smoke test: real Gmail account ingested, threads + topics structured correctly

## Stage 10: Real Execution Actions
- [ ] Real SendEmailAction (Gmail API)
- [ ] Real CreateEventAction (Calendar API)
- [ ] Stub actions: PostSlack, UpdateJira
- [ ] End-to-end test: real inbox → real structure → real context → real draft → approve → email sent

## Stage 11: Staging Deployment
- [ ] Supabase staging project (DB + Auth + Vault)
- [ ] Fly.io staging app (FastAPI + agents)
- [ ] GitHub Actions auto-deploy to staging on merge to main
- [ ] `/debug/state` endpoint (staging only) — returns ingested message count, topics, topic_state summaries, proposed actions for a user
- [ ] Automated smoke test in GitHub Actions post-deploy:
  - connect as test Google account
  - trigger sync cycle
  - wait for StructureGraph + ContextGraph to run
  - assert via `/debug/state`: messages ingested, topics created, actions proposed
- [ ] Manual verification: inspect `/debug/state` output on real inbox data

## Stage 12: UI (MVP)
- [ ] Chainlit app wired to session API
- [ ] 3-button approval widget (approve / edit / skip)
- [ ] Session agenda display
- [ ] Local session cache (for offline review)

## Stage 13: Production Deployment
- [ ] Supabase production project (separate from staging)
- [ ] Fly.io production app
- [ ] Secrets in Supabase Vault
- [ ] Promote staging image to production via GitHub Actions

## Stage 14: Context Builder Enhancement (Post-MVP)
- [ ] ContextGraph runs more frequently (every few hours, not just nightly)
- [ ] Contact priority inference from interaction patterns
- [ ] user_profile inference from observed behaviour
- [ ] Webhook ingestion (Google Push Notifications — replace polling)
- [ ] Topic deduplication and merging

## Stage 15: Scale (Post-MVP)
- [ ] Upstash Redis (swap in via abstraction layer)
- [ ] APScheduler job store → Redis (survives restarts)
- [ ] Rate limiting → Redis expiring counters
- [ ] Extract agents to Modal (if agent load outgrows FastAPI process)
- [ ] Evaluate LangGraph Cloud as managed agent runtime
