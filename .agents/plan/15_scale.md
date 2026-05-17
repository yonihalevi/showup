# Stage 15: Scale (Post-MVP)

## Goal
Swap in Redis for production-grade job persistence and rate limiting. Extract agent workloads if they outgrow the FastAPI process.

## Checklist
- [ ] Upstash Redis (serverless, no self-managed instance):
  - Connect via `REDIS_URL` env var
  - Abstract already in place from Stage 3 — just swap the implementation
- [ ] APScheduler job store → Redis:
  - Jobs survive FastAPI restarts
  - Multiple Fly.io instances don't double-schedule jobs
  - Use `APScheduler[redis]` job store with Upstash
- [ ] Rate limiting → Redis expiring counters:
  - Gmail API: 250 quota units/second per user — enforce in connector layer
  - Anthropic API: tokens/min limit — enforce in LLM factory
  - Use Redis `INCR` + `EXPIRE` pattern
- [ ] LangGraph session cache → Redis:
  - Cache pre-generated session agendas (avoid regenerating on reconnect)
  - TTL: 4 hours
- [ ] Evaluate LangGraph Cloud as managed agent runtime:
  - If agent CPU/memory on Fly.io becomes a bottleneck
  - LangGraph Cloud handles checkpointing, concurrency, scaling natively
- [ ] Extract agents to Modal (alternative to LangGraph Cloud):
  - Modal functions for ContextGraph and StructureGraph (background, stateless)
  - SessionGraph stays in FastAPI (stateful, user-facing)

## Key Files
- `showup/scheduler/redis_store.py` — Redis job store adapter
- `showup/connectors/rate_limiter.py` — Redis-backed rate limiting
- `showup/agents/session/cache.py` — Redis session cache

## Notes
- Redis abstraction was built in Stage 3 — this stage just swaps the backend, no graph changes
- Upstash Redis is free tier friendly for MVP scale
- LangGraph Cloud vs Modal: evaluate based on actual load — don't over-engineer before seeing real usage patterns
- This stage has no fixed deadline — triggered when performance issues arise
