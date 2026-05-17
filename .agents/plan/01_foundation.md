# Stage 1: Foundation ✓ COMPLETE

## Goal
Establish the project scaffold, database schema, RLS policies, and CI pipeline. Everything subsequent stages build on.

## Checklist
- [x] Project scaffold (folder structure, pyproject.toml, Makefile, docker-compose)
- [x] PostgreSQL + pgvector setup (`pgvector/pgvector:pg16` Docker image)
- [x] Alembic migrations — all core tables:
  - users, connector_credentials, sync_state
  - messages, events
  - contacts
  - topics, message_topics, topic_embeddings, topic_state
  - user_profile
  - actions, audit_log
- [x] Row-Level Security policies on all user-scoped tables
- [x] `FORCE ROW LEVEL SECURITY` — enforced even for table owner connections
- [x] `showup_app` non-superuser role — what FastAPI connects as in production
- [x] pgvector extension + `vector(1536)` column + ivfflat index on topic_embeddings
- [x] audit_log insert-only (UPDATE/DELETE revoked)
- [x] CI: GitHub Actions — unit tests on every push, integration tests on every PR

## Key Files
- `pyproject.toml` — dependencies, uv, ruff, mypy, pytest config
- `docker-compose.yml` — dev db (5432) + test db (5433)
- `Makefile` — `make env`, `make migrate`, `make test-unit`, `make test-integration`
- `showup/db/models/` — SQLAlchemy models for all 13 tables
- `showup/db/rls.py` — `rls_context(session, user_id)` context manager
- `alembic/versions/001_initial.py` — full schema migration
- `.github/workflows/ci.yml` — CI pipeline

## Tests
- **Unit** (2): `test_rls_context_sets_user_id`, `test_rls_context_rejects_invalid_uuid`
- **Integration** (5): tables exist, pgvector installed, vector column, RLS enabled, multi-user isolation

## Notes
- `SET LOCAL app.current_user_id` does not accept SQL parameters — UUID must be inlined after `uuid.UUID()` validation
- Superusers bypass `FORCE ROW LEVEL SECURITY` — integration tests run as `showup_app` role to prove isolation
