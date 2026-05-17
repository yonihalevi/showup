# ShowUp — Agent Context

## Project Goal
Personal assistant for busy professionals. Reads Gmail + Calendar, builds personal context, proposes and executes actions in a focused review session.

## How We Work
- Architecture is discussed section by section before any code is written
- After each decision, ARCHITECTURE.md is updated to reflect it
- Stages are completed sequentially — one stage to stability before the next
- Each stage file lives in `.agents/plan/`

## Key Decisions
- **Agent framework**: LangGraph (stateful, human-in-the-loop, PostgresSaver checkpointing)
- **Three agent graphs**:
  - StructureGraph — runs after each sync; organises messages into threads + topics
  - ContextGraph — runs nightly; builds personal context, runs TriageSubgraph
  - SessionGraph — user-initiated; presents actions, drafts responses, executes on approval
- **Database**: PostgreSQL + pgvector with Row-Level Security (not schema-per-user)
- **RLS**: enforced via `SET LOCAL app.current_user_id`; app connects as non-superuser `showup_app`
- **Body storage**: body_preview always stored; body_full fetched only for active/actionable topics
- **Embeddings**: topic label embeddings only (not message bodies) — enables cross-platform clustering
- **Personal context**: contacts (priority_level 1–5, relationship, relationship_context), topic_state (rolling summary + open_items), user_profile
- **No triage_items table** — ContextGraph writes proposed actions directly to actions table
- **Fake-first build**: entire pipeline built with FakeGmailConnector + per-graph fake LLMs first; real LLMs introduced one graph at a time with fixture verification; real connectors last
- **Deployment MVP**: Supabase (DB + Auth + pgvector) + Fly.io (FastAPI + agents)
- **Redis deferred to Stage 15** — abstracted from day one via in-memory fallbacks

## Package Manager
Always use `uv`: `uv venv`, `uv sync`, `uv run <cmd>`. Never bare pip.

## Permissions
- Always allowed: edit ARCHITECTURE.md, PLAN.md, any file in .agents/
- Ask before: creating any new source file
