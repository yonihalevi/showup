# ShowUp — Architecture Document

> This document is the reference for system design decisions. Read section by section. PLAN.md contains the staged build sequence.

---

## Table of Contents

1. [Vision & Design Principles](#1-vision--design-principles)
2. [System Layers Overview](#2-system-layers-overview)
3. [Ingestion Layer](#3-ingestion-layer)
4. [Storage Layer](#4-storage-layer)
5. [Knowledge Layer](#5-knowledge-layer)
6. [Agent Layer](#6-agent-layer)
7. [API Layer](#7-api-layer)
8. [Security Architecture](#8-security-architecture)
9. [Deployment Strategy](#9-deployment-strategy)
10. [Future Extensibility](#10-future-extensibility)

---

## 1. Vision & Design Principles

ShowUp makes overwhelmed professionals appear responsive and professional by doing the work of staying on top of communications — not by sending them more notifications, but by proposing resolved actions in focused sessions.

### Core Experience
The user opens the app when they have 10 minutes. ShowUp presents 3–5 items that need their attention, each with a proposed action (draft reply, meeting summary, delegation). The user approves, edits, or skips with one tap. ShowUp executes. Inbox debt shrinks.

### Design Principles

**1. Module boundaries are sacred.**
Every layer (ingestion, storage, knowledge, agents, API) communicates through explicit interfaces. No layer reaches into another's internals. This is what allows Gmail to be replaced by Slack without rewriting the triage agent.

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
│                        CLIENT LAYER                              │
│                                                                   │
│   Chainlit Chat (MVP)    →    Mobile / Desktop (future)         │
│                                                                   │
│   Role: display session agenda, receive user approval choices   │
└─────────────────────────────┬───────────────────────────────────┘
                              │  HTTPS / WebSocket / SSE
┌─────────────────────────────▼───────────────────────────────────┐
│                         API LAYER  (FastAPI)                     │
│                                                                   │
│   Endpoints: /auth  /sessions  /contacts  /connectors           │
│              /actions  /webhooks  /config                        │
│                                                                   │
│   Cross-cutting: JWT validation, RLS injection, rate limiting   │
└──────────────────┬───────────────────────┬──────────────────────┘
                   │                       │
┌──────────────────▼──────────┐  ┌─────────▼────────────────────┐
│       AGENT LAYER            │  │      INGESTION LAYER          │
│       (LangGraph)            │  │                               │
│                              │  │  ConnectorRegistry            │
│  TriageGraph                 │  │  ├── GmailConnector           │
│  SessionGraph                │  │  ├── CalendarConnector        │
│  ContextGraph (background)   │  │  ├── SlackConnector (stub)   │
│                              │  │  └── JiraConnector (stub)    │
└──────────────────┬──────────┘  │                               │
                   │              │  SyncScheduler (APScheduler) │
                   │              │  WebhookReceiver              │
                   └──────┬───────┴──────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────────┐
│                       STORAGE LAYER                              │
│                                                                   │
│   PostgreSQL 16 + pgvector                                       │
│   ├── Row-Level Security (per-user isolation)                    │
│   └── Tables: users, messages, events, contacts, triage_items,  │
│               actions, audit_log, connector_credentials,         │
│               sync_state, message_embeddings                     │
│                                                                   │
│   Redis                                                          │
│   └── Session state, APScheduler job store, rate-limit tokens   │
└─────────────────────────────────────────────────────────────────┘
```

**Data flows:**
- **Ingestion → Storage**: Connectors fetch from external APIs, normalize, write to `messages` and `events`.
- **Storage → Agents**: TriageGraph reads unactioned messages, scores them, writes `triage_items`. SessionGraph reads triage items, fetches thread context, proposes actions.
- **Agents → Execution**: After user approval, ExecutionAgent calls connector send methods (Gmail, Calendar) and logs to `audit_log`.
- **Client ↔ API**: Client streams session updates via SSE, sends approval decisions via REST.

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
├── thread_id          ← groups messages into conversations
├── subject, body_text, body_html
├── from_address, to_addresses, cc_addresses
├── received_at, is_read, labels
└── raw_metadata (JSONB) ← original API response preserved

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
contacts                    — relationship knowledge graph
triage_items                — agent output: what needs attention
actions                     — proposed → approved/executed, full audit trail
audit_log                   — INSERT-ONLY, every state change logged
message_embeddings          — pgvector(1536) for semantic retrieval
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

`message_embeddings` stores vector representations of message chunks for semantic similarity search. Used by the SessionGraph to retrieve relevant context when drafting a response (e.g., "find all messages where this contact discussed Project X").

```sql
CREATE TABLE message_embeddings (
    id          UUID PRIMARY KEY,
    user_id     UUID NOT NULL,
    message_id  UUID REFERENCES messages(id) ON DELETE CASCADE,
    embedding   vector(1536),
    chunk_text  TEXT
);
CREATE INDEX ON message_embeddings USING ivfflat (embedding vector_cosine_ops);
```

**Embedding model**: OpenAI `text-embedding-3-small` in MVP (pluggable via `embedding_service.py`). Can swap to Cohere, Voyage, or local models without schema changes.

### Redis

Used for:
- APScheduler job store (per-user sync jobs)
- Session state cache (active LangGraph checkpoints for fast retrieval)
- Rate-limit token buckets (per user per connector)

---

## 5. Knowledge Layer

The knowledge layer builds and maintains a model of the user's world: who they communicate with, at what trust level, in what context.

### Contact Profiles

The `contacts` table is the core of the knowledge graph:

```
contacts
├── email, display_name
├── trust_level (1–5)    ← 1: unknown/cold, 3: colleague, 5: key stakeholder
├── relationship         ← 'manager', 'direct_report', 'client', 'friend', ...
├── organization
├── last_interaction, interaction_count
└── metadata JSONB       ← project associations, shared threads, notes
```

**How trust is built:**
- MVP: defaults to 3 for all contacts. User can override.
- Post-MVP: ContextGraph infers trust from interaction frequency, reply latency, and whether the user initiates conversations.

### Thread Reconstruction

The `thread_service` takes a `thread_id` and reconstructs the conversation: the full chain of messages in order, with contact profiles attached to each sender. This is the context passed to the SessionGraph when drafting a reply.

### Semantic Retrieval

`retrieval_service` wraps pgvector queries. Given a query string (e.g., "what did Alice say about the Q3 deadline?"), it:
1. Embeds the query using the same model used at index time
2. Finds the top-K most similar message chunks via cosine distance
3. Returns those chunks + their source messages for the agent to use as context

### ContextGraph (Background)

Runs nightly. Builds and updates the knowledge graph without blocking user-facing requests:

```
load_recent_messages
  → upsert_contact_profiles    (update last_interaction, interaction_count)
  → cluster_threads            (group by project/topic using embeddings)
  → update_trust_scores        (heuristics → LLM-inferred post-MVP)
  → generate_embeddings        (embed new messages, write to message_embeddings)
```

---

## 6. Agent Layer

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

#### TriageGraph
Runs after each ingestion sync. Reads unactioned messages and calendar events, enriches them with contact context, scores and categorizes them, writes `triage_items`.

```
fetch_pending_messages
  → fetch_calendar_context
  → enrich_contacts               (load trust level, relationship for each sender)
  → score_and_categorize          (LLM: assign category + urgency score)
      Categories:
        needs_reply       — message requires a response from the user
        needs_summary     — a meeting/thread needs a recap sent to attendees
        needs_delegation  — a task needs to be forwarded to someone else
        fyi               — informational, no action needed
  → deduplicate_and_rank          (remove already-actioned, sort by urgency × trust)
  → write_triage_items
```

**TriageState:**
```python
class TriageState(TypedDict):
    user_id: str
    raw_messages: list[NormalizedMessage]
    calendar_events: list[NormalizedEvent]
    contact_map: dict[str, ContactProfile]
    scored_items: list[TriageItem]
    written_count: int
```

#### SessionGraph
The core product loop. User-initiated (or triggered by a scheduled notification). Presents items one at a time, drafts actions, waits for approval, executes.

```
load_agenda                         (fetch top-N pending triage_items)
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
Background, nightly. Described in Section 5.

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

This is the most important section for discussion. There is no single platform that optimally hosts all components of this system. The right approach is to accept that and choose the best fit per layer — while keeping the local and CI story simple.

### The Components to Deploy

| Component | Characteristics | Hosting Requirements |
|---|---|---|
| PostgreSQL + pgvector | Persistent, stateful, RLS | Managed Postgres with pgvector extension |
| Redis | Ephemeral, fast | Managed Redis |
| FastAPI (API server) | Long-running HTTP, SSE/WebSocket | Always-on process, Python runtime |
| APScheduler | Long-running background process | Runs inside FastAPI process |
| LangGraph agents | CPU/memory intensive, LLM calls, potentially long-running | Python runtime, can be async workers |
| Chainlit UI (MVP) | Web app, thin client | Static or server-rendered web |

---

### Option A: Supabase + Fly.io (Recommended for MVP)

The simplest production setup that covers all components cleanly.

```
┌─────────────────────────────────────────────────────────────┐
│                     SUPABASE                                 │
│                                                              │
│   PostgreSQL 16 + pgvector  ✓                               │
│   Row-Level Security        ✓  (core Supabase feature)      │
│   Supabase Auth             ✓  (replaces our JWT code)      │
│   Supabase Vault            ✓  (secrets management)         │
│   Connection pooling (PgBouncer)  ✓                         │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                      FLY.IO                                  │
│                                                              │
│   FastAPI application server  ✓                             │
│   APScheduler (runs inside FastAPI process)  ✓              │
│   LangGraph agents (run inside FastAPI process for MVP) ✓   │
│   Chainlit UI (separate Fly app or same)  ✓                 │
│                                                              │
│   Always-on VM, 256MB–512MB RAM sufficient for MVP          │
│   Autoscaling available when needed                         │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                    UPSTASH                                   │
│                                                              │
│   Redis (serverless, pay-per-request)  ✓                    │
│   Works from any cloud  ✓                                   │
└─────────────────────────────────────────────────────────────┘
```

**Pros:**
- Supabase Auth eliminates ~300 lines of JWT/session management code
- Supabase RLS is a first-class feature — documentation and tooling are excellent
- Fly.io supports long-running Python processes (APScheduler, WebSocket, SSE)
- Upstash Redis has a free tier and integrates with Supabase natively
- Everything has a generous free tier for development and testing

**Cons:**
- Fly.io is a general compute platform — agents run in the same process as the API server. This is fine for MVP but will need extraction at scale.
- No managed LangGraph hosting; agents are self-managed.

**Monthly cost at MVP scale (10–50 users):** ~$25–50/month total.

---

### Option B: Supabase + Modal (Recommended when agents need isolation)

When the agent workload grows, extract agents to [Modal](https://modal.com) — a serverless Python platform purpose-built for AI workloads.

```
┌─────────────────────────────────────────────────────────────┐
│  SUPABASE  (same as Option A — PostgreSQL, Auth, Vault)     │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                   FLY.IO (API only)                          │
│   FastAPI — HTTP, SSE/WebSocket, APScheduler trigger jobs   │
│   No LangGraph agents here                                   │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                     MODAL                                    │
│                                                              │
│   TriageGraph   ← triggered by APScheduler via HTTP call    │
│   SessionGraph  ← triggered by user session start           │
│   ContextGraph  ← triggered nightly                         │
│                                                              │
│   Pay per execution (not per hour)                          │
│   Auto-scales to zero between runs                          │
│   Full Python environment, GPU available if needed          │
└─────────────────────────────────────────────────────────────┘
```

**Why Modal for agents:**
- Agents are bursty: they run hard for 30 seconds, then nothing for 15 minutes
- Paying for always-on VM time for this workload is wasteful
- Modal's per-execution billing is ideal
- Modal supports LangGraph natively (it's just Python)
- Easy to add GPU-backed embedding or local model inference later

**Transition from Option A to B**: Change agent invocations in FastAPI from `await graph.ainvoke(...)` to `await modal_function.remote.aio(...)`. The graph code doesn't change.

---

### Option C: AWS AgentCore / Vertex AI Agent Engine (Future / Enterprise)

These are managed agent runtimes worth tracking but not recommended for MVP.

**AWS AgentCore (Bedrock)**
- Managed hosting for LangGraph and other agent frameworks
- Integrates with AWS IAM, CloudWatch, Secrets Manager
- Best fit if: your org is already on AWS and you want enterprise SLAs
- Cost: higher than Modal for bursty workloads; better for sustained high throughput

**Vertex AI Agent Engine (Google)**
- Google's managed agent platform
- Best fit if: using Google ADK (we're not) or deeply invested in Google Cloud
- Excellent for agents that call Google Workspace APIs (natural fit for Gmail/Calendar agents)
- LangGraph can deploy here but Google ADK has better native support

**Recommendation**: Revisit AgentCore or Vertex AI when the app reaches production scale with real users. For now, Modal is more cost-effective and operationally simpler.

---

### Option D: LangGraph Cloud

LangChain offers [LangGraph Cloud](https://langchain.com/langgraph) — hosted deployment of LangGraph graphs with built-in checkpointing, observability via LangSmith, and horizontal scaling.

- Still relatively new; pricing not yet finalized
- Would replace Modal as the agent runtime
- LangSmith observability is free for development; included in Cloud plans
- Worth evaluating when it reaches GA pricing stability

---

### Deployment Environments

```
┌─────────────────┬──────────────────────────────────────────────────┐
│  Environment    │  Stack                                            │
├─────────────────┼──────────────────────────────────────────────────┤
│  Local Dev      │  docker-compose                                   │
│                 │  Services: postgres (+ pgvector), redis,         │
│                 │            fastapi, chainlit                      │
│                 │  Ports: 5432, 6379, 8000, 8001                   │
│                 │  Hot reload for FastAPI and Chainlit              │
├─────────────────┼──────────────────────────────────────────────────┤
│  CI (GitHub     │  GitHub Actions                                   │
│  Actions)       │  services: postgres:16, redis:7 (docker)        │
│                 │  Run: pytest, alembic upgrade check, mypy        │
│                 │  Trigger: PR to main, push to main               │
├─────────────────┼──────────────────────────────────────────────────┤
│  Staging        │  Same as production, separate Supabase project   │
│                 │  Fly.io preview apps (auto-deploy per PR)        │
│                 │  Real Google OAuth with test accounts            │
├─────────────────┼──────────────────────────────────────────────────┤
│  Production     │  Option A (MVP): Supabase + Fly.io + Upstash     │
│  (MVP)          │  Option B (Scale): + Modal for agents            │
└─────────────────┴──────────────────────────────────────────────────┘
```

### Recommended Path

1. **Start local** — docker-compose, everything runs on your machine
2. **CI from day 1** — GitHub Actions tests on every PR, prevents regressions
3. **Deploy staging early** — Supabase + Fly.io free tier, real OAuth tested against staging
4. **Production = staging config** — promote the same container image, different env vars
5. **Extract agents to Modal** — when agent runtime starts competing with API latency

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

1. Add a new node to `SessionGraph` (or create a subgraph)
2. Add a new `triage_category` value ('needs_meeting_summary')
3. Add the corresponding `TriageGraph` scoring logic
4. Done. Existing flows are unaffected.

### Scaling the Agent Layer

- Extract agent graphs to Modal or LangGraph Cloud (interface doesn't change)
- Swap `PostgresSaver` for a Redis-backed checkpointer for lower latency
- Add horizontal workers: each SessionGraph run is independent, trivially parallelizable

### From CLI to Mobile

The API layer already speaks SSE and REST. A mobile app connects to the same endpoints. The Chainlit UI is replaced, nothing else changes.

---

*Next: [PLAN.md](PLAN.md) — staged build sequence, one stable module at a time.*
