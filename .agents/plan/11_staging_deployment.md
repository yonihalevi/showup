# Stage 11: Staging Deployment

## Goal
Deploy to a real staging environment. Set up automated deployment, a debug inspection endpoint, and a post-deploy smoke test that runs in CI.

## Checklist

### Infrastructure
- [ ] Supabase staging project:
  - PostgreSQL + pgvector extension enabled
  - Run migrations against Supabase DB
  - Google OAuth2 configured in Supabase Auth
  - Secrets in Supabase Vault (ANTHROPIC_API_KEY, TOKEN_ENCRYPTION_KEY)
- [ ] Fly.io staging app:
  - FastAPI + agents deployed
  - Environment variables injected from Fly.io secrets
  - Health check endpoint: `GET /health`

### CI/CD
- [ ] GitHub Actions: auto-deploy to staging on merge to main
  - Build Docker image
  - Push to Fly.io staging
  - Run post-deploy smoke test

### Debug Endpoint (staging only)
- [ ] `GET /debug/state?user_id=<id>` — returns JSON snapshot:
  ```json
  {
    "messages_ingested": 42,
    "topics_created": 7,
    "topic_state_summaries": [...],
    "proposed_actions": [...],
    "last_sync_at": "2026-03-01T09:00:00Z",
    "last_context_run_at": "2026-03-01T02:00:00Z"
  }
  ```
- [ ] Endpoint gated by staging-only flag (disabled in production)

### Automated Smoke Test
- [ ] GitHub Actions post-deploy job:
  1. Authenticate as test Google account
  2. Trigger sync cycle via `POST /sync/trigger`
  3. Wait for StructureGraph to complete (poll `/debug/state` until messages_ingested > 0)
  4. Trigger ContextGraph run via `POST /context/trigger`
  5. Assert via `/debug/state`: topics_created > 0, proposed_actions > 0
  6. Fail CI if assertions not met within timeout

### Manual Verification
- [ ] Inspect `/debug/state` on real staging inbox data
- [ ] Verify topic labels are sensible
- [ ] Verify proposed actions are appropriate

## Key Files
- `showup/api/routers/debug.py` — debug endpoint (staging only)
- `.github/workflows/ci.yml` — updated with deploy + smoke test jobs
- `fly.toml` — Fly.io app config
- `Dockerfile` — FastAPI app container

## Notes
- `/debug/state` is protected by staging flag, not just auth — it leaks internal state
- Smoke test uses a dedicated test Google account (not a real user's inbox)
- First time real pipeline runs against real data — expect to tune topic label quality here
