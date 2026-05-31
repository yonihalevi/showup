# Stage 5: Personal Context Services

## Goal
Build the query services that ContextGraph will use — thread reconstruction, topic retrieval, contact profiles. Verify these work correctly on the structured data produced by Stage 4 before building the full ContextGraph.

## Checklist
- [x] Thread reconstruction service (`showup/agents/context/thread_service.py`):
  - Query all messages by thread_id for a given topic
  - Attach contact profile to each message (sender_email → contact record)
  - Return ordered thread with contact metadata
- [x] Topic retrieval service (`showup/agents/context/topic_retrieval.py`):
  - Semantic search: embed query string → cosine similarity → top-k topics
  - Filter by user_id (RLS handles this, but explicit filter for clarity)
  - Return topic + latest topic_state summary
- [x] Contact upsert service (extended from Stage 4):
  - Increment `interaction_count` on each new message from contact
  - Update `last_interaction_at`
  - Priority level defaults to 3; ContextGraph will refine in Stage 6
- [x] `user_profile` stub — seeded with placeholder values at user onboarding:
  ```python
  {"communication_style": None, "role_description": None, "delegation_patterns": {}}
  ```
- [x] Verify via integration tests:
  - Thread reconstruction returns messages in correct order with contact profiles attached
  - Topic retrieval finds semantically similar topics (using stub embeddings from Stage 4)
  - Contact interaction_count increments correctly across multiple messages
  - user_profile seeded on first sync

## Key Files
- `showup/agents/context/thread_service.py`
- `showup/agents/context/topic_retrieval.py`
- `showup/agents/context/user_profile_service.py`
- `showup/agents/structure/contact_service.py` (interaction_count + last_interaction_at)

## Notes
- These services are pure DB query functions — no LLM calls, no graph state
- Topic retrieval uses pgvector similarity — confirm ivfflat index is being used (EXPLAIN ANALYZE)
- Stub embeddings (random vectors) will not produce meaningful similarity results; that's acceptable here — the plumbing is being verified, not the quality
