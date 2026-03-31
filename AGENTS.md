Read ARCHITECTURE.md file to undertsand the full project, goal and structure
Read PLAN.md file if exists to understand the execution plan and status.

## How We Work
- Architecture is discussed section by section before any code is written
- After each decision, ARCHITECTURE.md is updated to reflect it
- PLAN.md is the staged build sequence — elaborated as architecture is finalised
- One stage at a time, to stability, before moving to the next

## Key Decisions Made So Far
- **Agent framework**: LangGraph (stateful, human-in-the-loop, best ecosystem)
- **Three agent graphs**:
  - StructureGraph — runs after each sync, organises messages into threads + topics (no LLM at first, then real LLM introduced in Stage 4)
  - ContextGraph — runs on schedule, builds personal context (contacts, topic_state), identifies action candidates via TriageSubgraph
  - SessionGraph — user-initiated, presents proposed actions, drafts responses, executes after approval
- **Database**: PostgreSQL + pgvector, Row-Level Security for multi-tenancy (not schema-per-user)
- **Body storage**: hybrid — preview only at ingestion, full body fetched by ContextGraph for active topics only
- **Embeddings**: topic embeddings (normalised subject / LLM-inferred label), NOT message body embeddings — topics enable cross-platform clustering across Gmail, Slack, Jira etc.
- **Personal context schema**: contacts (priority_level, relationship, relationship_context), topic_state (rolling summary + open_items), user_profile — built and maintained by ContextGraph
- **No triage_items table** — ContextGraph writes proposed actions directly to the actions table
- **Deployment (MVP)**: Supabase (DB + Auth) + Fly.io (FastAPI) + Redis deferred to Stage 15
- **Client**: dumb — display and decision capture only. Sessions pre-generated server-side so client works on cached data when offline.
- **Build sequence**: full pipeline built with fake connectors + per-graph fake LLMs first, real LLMs introduced one graph at a time with fixture verification, real connectors last

## Permissions
- Always allowed: edit ARCHITECTURE.md and PLAN.md
- Ask before: creating any new file
