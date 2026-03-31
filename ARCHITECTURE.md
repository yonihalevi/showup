# ShowUp — Architecture Document

> This document is the reference for system design decisions. Read section by section. PLAN.md contains the staged build sequence.

---

## Table of Contents

1. [Vision & Design Principles](#1-vision--design-principles)
2. [System Layers Overview](#2-system-layers-overview)
3. [Ingestion Layer](#3-ingestion-layer)
4. [Storage Layer](#4-storage-layer)
5. [Agent Layer](#5-agent-layer)
6. [API Layer](#6-api-layer)
7. [Security Architecture](#7-security-architecture)
8. [Deployment Strategy](#8-deployment-strategy)
9. [Future Extensibility](#9-future-extensibility)

---

## 1. Vision & Design Principles

ShowUp makes overwhelmed professionals appear responsive and professional by doing the work of staying on top of communications — not by sending them more notifications, but by proposing resolved actions in focused sessions.

### Core Experience
The user opens the app when they have 10 minutes. ShowUp presents 3–5 items that need their attention, each with a proposed action (draft reply, meeting summary, delegation). The user approves, edits, or skips with one tap. ShowUp executes. Inbox debt shrinks.

### Design Principles

**1. Module boundaries are sacred.**
Every layer (ingestion, storage, agents, API) communicates through explicit interfaces. No layer reaches into another's internals. This is what allows Gmail to be replaced by Slack without rewriting any agent graph.

**2. The app is dumb. The backend is smart.**
The client (web, mobile, CLI) is a configuration and decision interface only. All ingestion, inference, and execution happens server-side. This means a mobile app can be added later without rebuilding anything.

**3. Multi-tenancy is enforced at the database, not the application.**
Row-Level Security (RLS) in PostgreSQL means that even if application code has a bug, one user's data cannot leak to another. Security is structural, not relying on developer discipline.

**4. Security is not an afterthought.**
This application handles OAuth tokens to personal email, calendar, and chat. Encryption at rest, audit logging, and least-privilege service accounts are built in from the start.

**5. Build for iteration, not for scale.**
MVP uses the simplest hosting that works. Interfaces are defined so components can be extracted to specialized infrastructure when needed — not before.

---

## 2. System Layers Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                             │
│                                                                 │
│   Chainlit Chat (MVP)    →    Mobile / Desktop (future)         │
│                                                                 │
│   Role: display session agenda, receive user approval choices   │
└─────────────────────────────┬───────────────────────────────────┘
                              │  HTTPS / WebSocket / SSE
┌─────────────────────────────▼───────────────────────────────────┐
│                         API LAYER  (FastAPI)                    │
│                                                                 │
│   Endpoints:                                                    │
│     GET  /auth/oauth/google      → redirect to Google OAuth     │
│     GET  /auth/oauth/callback    → exchange code for tokens     │
│     POST /auth/token/refresh     → rotate access token          │
│     POST /sessions               → start a new review session   │
│     GET  /sessions/{id}/stream   → SSE stream of session events │
│     POST /sessions/{id}/approve  → submit approve/edit/skip     │
│     GET  /connectors             → list connected sources       │
│     POST /connectors/{type}      → connect a new source (OAuth) │
│     DELETE /connectors/{type}    → disconnect a source          │
│     GET  /contacts               → list known contacts          │
│     PATCH /contacts/{email}      → override trust/relationship  │
│     GET  /actions/history        → past executed actions        │
│     POST /actions/{id}/retry     → re-execute a failed action   │
│     POST /webhooks/google        → receive Google push events   │
│     GET  /config                 → user preferences             │
│     PATCH /config                → update preferences           │
│                                                                 │
│   Cross-cutting: JWT validation, RLS injection, rate limiting   │
└──────────────────┬───────────────────────┬──────────────────────┘
                   │                       │
┌──────────────────▼──────────┐  ┌─────────▼────────────────────┐
│       AGENT LAYER           │  │      INGESTION LAYER         │
│       (LangGraph)           │  │                              │
│                             │  │  ConnectorRegistry           │
│  StructureGraph             │  │  ├── GmailConnector          │
│  ContextGraph               │  │  ├── CalendarConnector       │
│  SessionGraph               │  │  ├── SlackConnector (stub)   │
│                             │  │  └── JiraConnector (stub)    │
└──────────────────┬──────────┘  │                              │
                   │             │  SyncScheduler (APScheduler) │
                   │             │  WebhookReceiver (post-MVP)  │
                   │             └──────────────┬───────────────┘
                   └──────────────┬─────────────┘
                                  │
┌─────────────────────────────────▼──────────────────────────────┐
│                       STORAGE LAYER                            │
│                                                                │
│   PostgreSQL 16 + pgvector                                     │
│   ├── Row-Level Security (per-user isolation)                  │
│   └── Tables: users, messages, events,                        │
│               topics, message_topics, topic_embeddings,        │
│               topic_state, contacts, user_profile,            │
│               actions, audit_log, connector_credentials,      │
│               sync_state                                       │
│                                                                │
│   Redis (deferred to Stage 15 — abstracted from day one)      │
└────────────────────────────────────────────────────────────────┘
```

**Data flows:**
- **Ingestion → Storage**: Connectors fetch from external APIs, normalise, write `messages` and `events` (preview only).
- **StructureGraph**: runs after each sync — groups messages into threads, assigns topics, upserts contacts.
- **ContextGraph**: runs on schedule — updates `topic_state` and `contacts`, identifies action candidates via TriageSubgraph, writes proposed actions.
- **SessionGraph**: user-initiated — reads proposed actions, drafts responses, streams to client, awaits approval, executes.
- **Client ↔ API**: client streams session updates via SSE, sends approve/edit/skip decisions via REST.

---

## 3. Ingestion Layer

### Connector Interface

Every data source implements `BaseConnector`. The interface is the only contract the rest of the system depends on.

```python
class BaseConnector(ABC):
    connector_type: str  # 'gmail', 'calendar', 'slack', ...

    async def fetch_messages(self, since_cursor: str | None
        ) -> tuple[list[NormalizedMessage], str]: ...

    async def fetch_events(self, since_cursor: str | None
        ) -> tuple[list[NormalizedEvent], str]: ...

    async def send_message(self, payload: dict) -> str: ...
    async def refresh_credentials(self) -> dict: ...
```

**`since_cursor`** is the mechanism for incremental sync:
- Gmail: `historyId` (fetches only changes since last poll)
- Google Calendar: `syncToken` (fetches only changed events)
- Slack (future): message timestamp
- Stored in `sync_state` table per user per connector

### Normalized Schemas

All connectors produce the same output types regardless of source:

```
NormalizedMessage
├── id, user_id, connector_type, external_id
├── thread_id            ← groups messages into conversations
├── subject
├── body_preview         ← first ~500 chars, always stored
├── body_full            ← NULL until triage marks item as actionable
├── body_stored_at       ← timestamp when full body was fetched
├── from_address, to_addresses, cc_addresses
├── received_at, is_read, labels
└── raw_metadata (JSONB) ← original API response preserved

Body storage strategy:
- Sync ingests all messages → stores preview + metadata only
- ContextGraph scores from preview (sufficient for categorization)
- Items scored needs_reply / needs_summary / needs_delegation
  → full body fetched and stored before SessionGraph runs
- Items scored fyi or skipped → full body never fetched
- Result: full content stored for ~10-20% of messages (actionable only)
- Privacy benefit: a DB breach exposes previews, not full inboxes

NormalizedEvent
├── id, user_id, connector_type, external_id
├── title, description, location, meeting_link
├── start_time, end_time
├── attendees[], organizer
└── status (confirmed / cancelled / tentative)
```

### Sync Strategy

**MVP: polling via APScheduler** — every 15 minutes per user.
- Simple to deploy, no webhook infrastructure needed
- Per-user jobs stored in Redis (APScheduler job store)
- Cursor-based delta sync keeps API calls minimal

**Post-MVP: webhooks** — Google Push Notifications for near-real-time.
- Gmail: `users.watch()` registers a Pub/Sub subscription
- Calendar: `events.watch()` same pattern
- Webhook receiver is already stubbed in the API layer (`/webhooks`)
- Switching from polling to webhooks is additive — polling job is stopped, webhook receiver is activated

### MVP Connectors

| Connector | Status | Notes |
|---|---|---|
| GmailConnector | Build | `historyId` delta sync, OAuth2 PKCE flow |
| CalendarConnector | Build | `syncToken` delta sync, same OAuth credentials as Gmail |
| SlackConnector | Stub | Raises `ConnectorNotAvailable` with friendly message |
| JiraConnector | Stub | Same |

---

## 4. Storage Layer

### Primary Database: PostgreSQL 16 + pgvector

PostgreSQL handles all persistent state. pgvector is an extension that adds vector column types and similarity search — no separate vector database needed for MVP volumes.

### Key Tables

```
users                       — UUID PK, email, settings JSONB
connector_credentials       — encrypted OAuth tokens per user+connector
sync_state                  — last sync cursor per user+connector
messages                    — normalized inbound messages
events                      — normalized calendar events
topics                      — inferred subjects/projects, cross-platform
message_topics              — many-to-many: messages ↔ topics
topic_embeddings            — pgvector(1536) per topic, for clustering
contacts                    — relationship knowledge graph
actions                     — proposed → approved/executed, full audit trail
audit_log                   — INSERT-ONLY, every state change logged
```

### Multi-Tenant Isolation: Row-Level Security

Every user-scoped table has an RLS policy:

```sql
-- Example on the messages table
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;

CREATE POLICY user_isolation ON messages
    USING (user_id = current_setting('app.current_user_id')::uuid);
```

At the start of every database transaction, the API layer sets:

```sql
SET LOCAL app.current_user_id = '<uuid>';
```

This is done in a FastAPI dependency (`rls_context()`) that wraps every request. It is structurally impossible to forget — any request that doesn't call the dependency can't get a database session.

**Why RLS over schema-per-tenant**: Schema-per-tenant gives stronger isolation guarantees but multiplies migration complexity by the number of users. For this application, RLS gives sufficient isolation with manageable operational overhead.

### Vector Storage: pgvector

pgvector stores and searches topic embeddings. The key design decision: **we embed topics, not message bodies.**

**Why not message bodies:**
- Messages in the same thread can contradict each other ("let's meet tomorrow" / "let's reschedule, not urgent") — a body embedding captures one moment, not the subject
- Messages across platforms (email, Slack, Jira) about the same project share no `thread_id` — body embeddings won't connect them

**What we embed instead — normalised topic labels:**
- Email: strip Re:/Fwd: prefixes → embed the cleaned subject line
- Slack/Jira (future): no subject exists → lightweight LLM call infers a topic label → embed that

```
Email:   "Re: Re: Project X launch — timeline"
         → normalise → "Project X launch — timeline"
         → embed → store in topic_embeddings

Slack:   channel #project-x, "pushed the deadline again"
         → LLM infers → "Project X deadline"
         → embed → store in topic_embeddings
```

Similarity search then finds all messages *about* the same subject regardless of platform or thread. The triage agent reads the actual messages in each topic cluster to determine urgency and action — the embedding only answers "what is this about?", never "how urgent is this?"

```sql
CREATE TABLE topics (
    id          UUID PRIMARY KEY,
    user_id     UUID NOT NULL,
    label       TEXT NOT NULL,       -- normalised topic string
    source_hint TEXT,                -- 'email_subject', 'llm_inferred'
    created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE topic_embeddings (
    id          UUID PRIMARY KEY,
    user_id     UUID NOT NULL,
    topic_id    UUID REFERENCES topics(id) ON DELETE CASCADE,
    embedding   vector(1536)
);
CREATE INDEX ON topic_embeddings USING ivfflat (embedding vector_cosine_ops);

CREATE TABLE message_topics (
    message_id  UUID REFERENCES messages(id) ON DELETE CASCADE,
    topic_id    UUID REFERENCES topics(id) ON DELETE CASCADE,
    PRIMARY KEY (message_id, topic_id)
);
```

**Embedding model**: OpenAI `text-embedding-3-small` in MVP (pluggable via `embedding_service.py`). Topic strings are short — embedding cost is negligible.

### Redis

Used for:
- APScheduler job store (per-user sync jobs)
- Session state cache (active LangGraph checkpoints for fast retrieval)
- Rate-limit token buckets (per user per connector)

**MVP approach — Redis deferred:** Redis is not required for the initial implementation. Each concern is abstracted behind an interface so Redis can be swapped in at Stage 11 without touching business logic:

| Concern | MVP implementation | With Redis |
|---|---|---|
| APScheduler job store | In-memory (jobs re-register on restart) | `RedisJobStore` |
| Rate limiting | In-memory counter per process | Redis expiring counter |
| Session state cache | Read directly from PostgreSQL checkpoint | Redis fast-access copy |

**In local dev**: Redis runs in docker-compose for parity with the scaled environment, but the app works correctly without it. Upstash is added in production at Stage 11.

---

### Personal Context Schema

Three tables hold the user's personal context — built and maintained by ContextGraph:

**contacts** — who the user communicates with
```
contacts
├── email, display_name
├── priority_level (1–5)      ← importance/seniority; drives urgency scoring
│                                1: unknown/cold  3: colleague  5: key stakeholder
├── relationship               ← 'direct_manager', 'direct_report', 'peer',
│                                  'executive', 'colleague', 'customer', 'vendor',
│                                  'friend', 'parent', 'sibling', 'spouse'
├── relationship_context TEXT  ← e.g. "peer but also close friend, casual tone ok"
├── organization
├── last_interaction, interaction_count
└── metadata JSONB
```
Priority drives triage urgency. Tone is NOT stored here — inferred per-conversation from topic history and `relationship_context`.

**topic_state** — where things stand on each active topic, per user
```
topic_state
├── id, user_id, topic_id
├── status                ← 'active', 'pending', 'resolved', 'stale'
├── summary TEXT          ← rolling single-paragraph narrative, replaced each update
├── open_items TEXT[]     ← e.g. ["Bob's approval pending", "budget not confirmed"]
├── last_activity_at
└── updated_at
```
Not a log — a rolling summary that ContextGraph overwrites after each pass.

**user_profile** — the user themselves
```
user_profile
├── user_id
├── summary TEXT          ← professional domain, expertise
├── writing_style TEXT    ← tone preferences, sign-off style, formality defaults
├── delegation_patterns   ← who they delegate to for what type of task
└── updated_at
```
MVP: seeded manually at onboarding. Post-MVP: ContextGraph infers from observed behaviour.

**Thread reconstruction**: threads are long-term storage in PostgreSQL, queried on demand by `thread_id`. For cross-platform context, the agent queries by `topic_id` to retrieve messages across connectors that share the same subject.

**How graphs read and write:**
```
StructureGraph  → WRITES: messages → threads, assigns topics, upserts contacts
                → READS:  existing topics (similarity match before creating new)

ContextGraph    → WRITES: topic_state, contact priority, user_profile
                → READS:  topics, messages, contacts

SessionGraph    → READS:  topic_state, contacts, user_profile, thread messages
                → WRITES: actions + audit_log only
```

---

## 5. Agent Layer

### Framework: LangGraph

LangGraph was chosen over Google ADK and AWS Strands for the following reasons:

| Factor | LangGraph | Google ADK | AWS Strands |
|---|---|---|---|
| Maturity | v1.0 GA, 90M+ downloads | Growing, Google-backed | v1.0, newest of three |
| Stateful workflows | Best-in-class checkpointing | Good | Good |
| Human-in-the-loop | Native (interrupt/resume) | Supported | Supported |
| Ecosystem | 400+ LangChain integrations | Google-native | AWS-native |
| Multi-tenant patterns | Well documented | Less documented | Extensible |
| Observability | LangSmith (first-class) | Vertex AI tracing | CloudWatch |

**The decisive factor**: SessionGraph requires pausing execution, persisting state, waiting for a human decision, and resuming — potentially minutes or hours later. LangGraph's `PostgresSaver` checkpointer does this natively. Implementing this manually would replicate LangGraph.

### Three Agent Graphs

#### StructureGraph
Runs after each ingestion sync. Lightweight and mechanical — no LLM calls for scoring. Its job is to take raw messages and build structure: threads and topic associations.

```
fetch_new_messages
  → reconstruct_threads           (group by thread_id, order chronologically)
  → assign_topics                 (normalise subject → find matching topic by vector
                                   similarity → attach, or create new topic if none found)
  → upsert_contacts               (ensure sender exists in contacts table)
  → store_body_previews           (write preview; body_full stays NULL until ContextGraph)
```

**StructureState:**
```python
class StructureState(TypedDict):
    user_id: str
    new_messages: list[NormalizedMessage]
    threads_updated: list[str]      # thread_ids touched
    topics_assigned: list[str]      # topic_ids assigned
    contacts_upserted: list[str]    # emails seen
```

#### SessionGraph
The core product loop. User-initiated (or triggered by a scheduled notification). Consumes proposed actions prepared by ContextGraph — presents them one at a time, drafts content, waits for approval, executes.

```
load_agenda                         (fetch top-N proposed actions from actions table)
  → select_next_item
  → fetch_thread_context            (thread reconstruction + semantic retrieval)
  → draft_action                    (LLM: generate proposed response/action)
  → present_to_user                 (stream to client via SSE)
  → await_approval ────────────── APPROVE → execute_action → log_audit ──┐
                   ──────────────   EDIT  → apply_edit → execute_action → log_audit ──┐
                   ──────────────   SKIP  → mark_skipped ──────────────────────────────┤
                                                                                        │
  ← ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ loop to select_next_item ─ ─ ─ ─ ─ ─ ─ ┘
  → session_summary                 (when agenda exhausted)
```

**Checkpointing**: `PostgresSaver` persists the full `SessionState` after every node. If the user closes the app mid-session, the graph resumes from the exact point when they return.

**Human-in-the-loop**: `await_approval` uses LangGraph's `interrupt()` — the graph pauses, the state is checkpointed, and execution resumes when the API receives the user's decision.

#### ContextGraph
Runs on a schedule (initially nightly, more frequently post-MVP). This is where reasoning happens — it reads the structured knowledge built by StructureGraph and determines what needs attention. The TriageSubgraph runs inside it per topic.

```
load_active_topics
  → for each topic:
      → fetch_recent_messages         (messages since last context run)
      → fetch_full_bodies             (write body_full for messages on active topics)
      → update_topic_state            (LLM: refresh summary + open_items)
      → [TriageSubgraph] ─────────────────────────────────────────────────────┐
            → score_urgency           (LLM: how urgent is action on this topic?)  │
            → classify_action         (needs_reply / needs_summary /              │
                                       needs_delegation / fyi)                    │
            → write_proposed_action   (persist to actions table if not fyi)    ───┘
  → update_contact_priorities         (adjust based on interaction patterns)
```

**Why TriageSubgraph lives inside ContextGraph:**
Urgency scoring requires knowing the topic's current state — a message on a topic already resolved scores lower than the same message on a topic with open items. By running inside ContextGraph, triage always sees the freshly updated `topic_state` before scoring.

**ContextState:**
```python
class ContextState(TypedDict):
    user_id: str
    active_topics: list[TopicState]
    updated_topics: list[str]         # topic_ids refreshed
    actions_proposed: int             # count written to actions table
```

### LLM Configuration

The LLM is configured through a factory in `agents/shared/llm.py`. Default is Claude (Anthropic SDK). Swappable to GPT-4o or any LangChain-compatible model without changing graph code.

```python
# agents/shared/llm.py
def get_llm(model: str = settings.DEFAULT_LLM) -> BaseChatModel:
    if model.startswith("claude"):
        return ChatAnthropic(model=model, ...)
    elif model.startswith("gpt"):
        return ChatOpenAI(model=model, ...)
    raise ValueError(f"Unsupported model: {model}")
```

---

## 7. API Layer

### FastAPI Application

Async throughout. Endpoints organized by domain:

| Router | Endpoints | Purpose |
|---|---|---|
| `/auth` | `GET /oauth/google`, `GET /oauth/callback`, `POST /token/refresh` | Google OAuth2 flow, JWT issue |
| `/sessions` | `POST /sessions`, `GET /sessions/{id}/stream`, `POST /sessions/{id}/approve` | Session lifecycle |
| `/connectors` | `GET /connectors`, `POST /connectors/{type}/connect`, `DELETE /connectors/{type}` | Manage integrations |
| `/contacts` | `GET /contacts`, `PATCH /contacts/{email}` | View and override contact profiles |
| `/actions` | `GET /actions/history`, `POST /actions/{id}/retry` | View history, retry failed actions |
| `/webhooks` | `POST /webhooks/google` | Google Push Notification receiver (post-MVP) |
| `/config` | `GET /config`, `PATCH /config` | User preferences, notification settings |

### Request Lifecycle

Every authenticated request goes through:

```
Request
  → JWT middleware           (validate token, extract user_id)
  → DB dependency            (open async session)
  → RLS dependency           (SET LOCAL app.current_user_id)
  → Route handler
  → Response
  → (session auto-commits or rolls back on exception)
```

### Streaming Sessions

The session approval loop streams updates to the client using **Server-Sent Events (SSE)**:

```
Client: GET /sessions/{id}/stream
Server: text/event-stream

Events:
  data: {"type": "agenda_loaded", "count": 4}
  data: {"type": "item_presented", "item": {...}, "draft": "..."}
  data: {"type": "action_executed", "action_id": "...", "status": "sent"}
  data: {"type": "session_complete", "summary": "..."}
```

The client posts approval decisions to a separate endpoint:
```
POST /sessions/{id}/approve
Body: {"action": "approve" | "edit" | "skip", "edited_content": "..."}
```

LangGraph's `interrupt()` + `PostgresSaver` bridges the gap: the SSE stream pauses, the approval POST resumes the graph.

---

## 8. Security Architecture

### OAuth Token Storage

OAuth tokens (access token, refresh token) are encrypted at rest using **Fernet symmetric encryption** before writing to `connector_credentials`. The encryption key is injected from an environment variable (`SHOWUP_FERNET_KEY`), never stored in the database.

In production, `SHOWUP_FERNET_KEY` is sourced from a secrets manager (AWS Secrets Manager, GCP Secret Manager, or Supabase Vault), not from environment files.

```python
# security/token_encryption.py
from cryptography.fernet import Fernet

def encrypt_token(plaintext: str) -> bytes:
    return Fernet(settings.FERNET_KEY).encrypt(plaintext.encode())

def decrypt_token(ciphertext: bytes) -> str:
    return Fernet(settings.FERNET_KEY).decrypt(ciphertext).decode()
```

### Audit Log

Every agent action — proposed, approved, edited, skipped, executed, failed — writes an immutable row to `audit_log`. The application database user has INSERT privilege only on this table. No UPDATE, no DELETE. This is enforced at the database level, not in application code.

### Scopes

Gmail OAuth is requested with the minimum necessary scopes:
- `gmail.readonly` — for ingestion
- `gmail.send` — for sending replies
- `calendar.readonly` — for event ingestion
- `calendar.events` — for creating events

These are requested separately. Users can connect Gmail without Calendar and vice versa.

### JWT

Short-lived access tokens (15 minutes) + long-lived refresh tokens (30 days). Refresh tokens are stored hashed in the database. On rotation, old tokens are invalidated.

---

## 9. Deployment Strategy

No single platform optimally hosts all components. The strategy is to choose the best fit per layer, keep environments consistent, and allow each layer to be upgraded independently as the system grows.

---

### Environment 1: Local Development

Everything runs on your laptop via `docker-compose`. No cloud accounts needed to develop and test.

```
docker-compose up
  ├── postgres:16 (+ pgvector extension)   → localhost:5432
  ├── fastapi (hot reload)                 → localhost:8000
  └── chainlit (hot reload)                → localhost:8001
```

- **No Redis locally** — in-memory APScheduler, in-memory rate limiting (deferred to Stage 12)
- **Real Google OAuth** — you register a dev OAuth app in Google Cloud Console once, use it locally
- **LangGraph agents run inside FastAPI process** — same as production MVP, no special setup
- **LangSmith** — free account, trace all agent runs locally from day one
- Hot reload on code changes for both FastAPI and Chainlit

A single `make dev` command starts everything. A `make test` command runs the full test suite against the local postgres instance.

---

### Environment 2: CI (GitHub Actions)

Two test tiers with different triggers:

```
On every commit (push to any branch):
  → unit tests only (~1 min)
  → mypy type checking

On every PR to main:
  → unit tests + full integration tests (~3-5 min)
  → migration check
  → mypy type checking
```

#### Unit Tests (every commit)

Fast, no infrastructure. Test individual components in isolation:
- Connector normalizers: Gmail API response → `NormalizedMessage`
- Topic service: subject normalisation, similarity matching logic
- Security: token encryption/decryption, JWT encode/decode
- Action validators: payload validation for each action type

No DB, no LLM, no Docker. Target: under 60 seconds.

#### Integration Tests (every PR)

Full docker-compose stack — real PostgreSQL, real Alembic migrations, real RLS policies. Uses `FakeGmailConnector` and `FakeLLM` to simulate external services deterministically.

```yaml
# GitHub Actions
services:
  postgres:
    image: pgvector/pgvector:pg16

steps:
  - docker-compose up -d
  - wait for health checks
  - alembic upgrade head
  - pytest tests/integration/
```

**FakeGmailConnector** returns fixture messages from JSON files instead of calling the Gmail API. Same `BaseConnector` interface — everything downstream is real.

**FakeLLM** is a lookup table — given a prompt type, returns a deterministic fixture response. Tests the graph routing and DB writes, not the LLM's quality.

```
Fixture file structure (one file per scenario):

  scenario:          "thread_needs_reply"
  messages:          [ array of NormalizedMessage ]
  llm_responses:
    classify_action: { category, urgency, reasoning }
    draft_action:    { draft }
    update_topic:    { summary, open_items }
  expected_db_state:
    topics_created:  1
    actions_proposed: 1
    action_category: "needs_reply"
```

**Fixture scenarios (6–8 total, one per code path):**

| Scenario | Tests |
|---|---|
| `thread_needs_reply` | StructureGraph threads + ContextGraph proposes reply action |
| `meeting_needs_summary` | Calendar event + ContextGraph proposes summary action |
| `needs_delegation` | ContextGraph identifies delegation + contact lookup |
| `fyi_no_action` | Message scored fyi — no action proposed |
| `topic_deduplication` | Two threads on same subject → one topic, not two |
| `multi_user_isolation` | User A's messages invisible to User B (RLS enforced) |
| `session_approve` | SessionGraph presents action → approve → executed + audit log written |
| `session_skip` | SessionGraph presents action → skip → marked skipped, next item loaded |

**Test structure:**
```
tests/
  fixtures/
    thread_needs_reply.json
    meeting_needs_summary.json
    needs_delegation.json
    fyi_no_action.json
    topic_deduplication.json
    multi_user_isolation.json
    session_approve.json
    session_skip.json
  unit/
    test_normalizer.py
    test_topic_service.py
    test_security.py
  integration/
    test_structure.py
    test_context.py
    test_session.py
    test_isolation.py
```

---

### Environment 3: Staging

A real hosted environment used for integration testing with actual Google accounts before promoting to production.

```
Supabase (free tier project)    ← separate from production DB
  PostgreSQL + pgvector + RLS

Fly.io (shared-cpu-1x, 256MB)  ← same Docker image as production
  FastAPI + agents + Chainlit

Google OAuth app (separate)     ← staging redirect URIs
```

- Auto-deploys on merge to main via GitHub Actions
- Real Gmail/Calendar sync tested here with a dedicated test Google account
- Identical config to production — only env vars differ (DB URL, OAuth secrets)

---

### Environment 4: Production — MVP (Supabase + Fly.io)

The simplest production setup that covers all components with minimal operational overhead.

```
┌──────────────────────────────────────────────────┐
│                   SUPABASE                        │
│  PostgreSQL 16 + pgvector                        │
│  Row-Level Security  (core Supabase feature)     │
│  Supabase Auth       (OAuth + JWT managed)       │
│  Supabase Vault      (secrets storage)           │
│  PgBouncer           (connection pooling)        │
└──────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────┐
│                    FLY.IO                         │
│  FastAPI app server                              │
│  APScheduler (in-process, in-memory job store)  │
│  LangGraph agents (in-process)                  │
│  Chainlit UI                                     │
│  Always-on VM — shared-cpu-2x, 512MB            │
└──────────────────────────────────────────────────┘
```

- **Cost at MVP scale (1–50 users):** ~$25–50/month total
- **Supabase Auth** replaces custom JWT code — Google OAuth flow handled by Supabase
- **No Redis** — APScheduler jobs re-register on restart (acceptable at this scale)
- Deploy: `fly deploy` from CI on merge to main, same Docker image as staging

---

### Environment 5: Production — Scale (+ Modal for agents)

When agent workload grows and starts competing with API latency, extract agents to Modal — a serverless Python platform built for AI workloads.

```
┌──────────────────────────────────────────────────┐
│  SUPABASE  (unchanged from MVP)                  │
└──────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────┐
│  FLY.IO  (API only)                              │
│  FastAPI — HTTP, SSE, APScheduler (triggers)     │
│  No agents here                                  │
└──────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────┐
│                   MODAL                         │
│  StructureGraph  ← triggered after each sync    │
│  ContextGraph    ← triggered nightly            │
│  SessionGraph    ← triggered by session start   │
│  Pay per execution, scales to zero between runs │
└─────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────┐
│                  UPSTASH REDIS                   │
│  APScheduler job store (survives restarts)       │
│  Rate-limit counters                             │
└──────────────────────────────────────────────────┘
```

**Why agents are bursty:** StructureGraph runs for ~10 seconds after each sync, then nothing for 15 minutes. ContextGraph runs for minutes once a night. Paying for always-on compute for this pattern is wasteful. Modal bills per execution-second.

**Transition cost:** change agent invocations in FastAPI from `await graph.ainvoke(...)` to `await modal_fn.remote.aio(...)`. Graph code does not change.

---

### Long-Term Options (Watch, Don't Act Yet)

**LangGraph Cloud** — managed hosting for LangGraph graphs with built-in checkpointing and LangSmith observability. Would replace Modal. Evaluate when pricing stabilises.

**AWS AgentCore / Vertex AI Agent Engine** — managed agent runtimes for enterprise scale and SLAs. Relevant only if the business moves onto AWS or Google Cloud infrastructure broadly.

---

### Deployment Path Summary

```
Stage 1–9    Local docker-compose + CI + Staging + Supabase/Fly.io production
Stage 12     Add Upstash Redis + extract agents to Modal
Future       Evaluate LangGraph Cloud or managed agent runtimes
```

---

## 10. Future Extensibility

### Adding a New Connector (e.g., Slack)

1. Create `showup/connectors/slack/connector.py` implementing `BaseConnector`
2. Create `showup/connectors/slack/normalizer.py` mapping Slack events → `NormalizedMessage`
3. Register in `ConnectorRegistry`
4. Add OAuth scopes to the auth router
5. Done. No changes to agents, storage, or API routing.

### Adding a New Action (e.g., post to Slack)

1. Create `showup/actions/post_slack.py` implementing `BaseAction`
2. Register in `ActionRegistry`
3. Update SessionGraph prompt to include the new action type as a possibility
4. Done.

### Adding a New Agent Capability (e.g., summarize a meeting)

1. Add a new action category value ('needs_meeting_summary') to ContextGraph's TriageSubgraph
2. Add the corresponding scoring logic in ContextGraph
3. Add a new node or branch to SessionGraph to handle the new draft type
4. Done. Existing flows are unaffected.

### Scaling the Agent Layer

- Extract agent graphs to Modal or LangGraph Cloud (interface doesn't change)
- Swap `PostgresSaver` for a Redis-backed checkpointer for lower latency
- Add horizontal workers: each SessionGraph run is independent, trivially parallelizable

### From CLI to Mobile

The API layer already speaks SSE and REST. A mobile app connects to the same endpoints. The Chainlit UI is replaced, nothing else changes.

---

*Next: [PLAN.md](PLAN.md) — staged build sequence, one stable module at a time.*
