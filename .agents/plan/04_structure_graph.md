# Stage 4: StructureGraph — fake then real LLM

## Goal
Build the StructureGraph that organises ingested messages into threads and topics. Verify with FakeStructureLLM first, then swap to real Claude and verify output matches fixtures.

## Checklist

### Graph Implementation
- [x] `StructureState` TypedDict:
  ```python
  class StructureState(TypedDict):
      user_id: str
      new_messages: list[NormalizedMessage]
      threads_updated: list[str]
      topics_assigned: list[str]
      contacts_upserted: list[str]
  ```
- [x] StructureGraph nodes:
  - `reconstruct_threads` — group messages by thread_id, link in DB
  - `assign_topics` — call topic service + FakeStructureLLM to assign/create topics
  - `upsert_contacts` — create or update contact record for each new sender
  - `store_body_previews` — no-op in Stage 4 (body_preview already written by sync_runner)

### Supporting Services
- [x] Topic service (`showup/agents/structure/topic_service.py`):
  - Normalise subject line (strip Re:/Fwd: prefixes, title case)
  - Exact-match deduplication on normalised label
  - Vector similarity search deferred to Stage 9 (random vectors produce meaningless distances)
  - Create new topic + embedding if no match
- [x] Embedding service (`showup/agents/shared/embedding_service.py`):
  - Generate `vector(1536)` for a topic label string
  - Stub implementation (random Gaussian vector) — real text-embedding-3-small in Stage 9
  - Uses `CAST(:embedding AS vector)` — not `::vector` cast (asyncpg parameter parsing)
- [x] Contact upsert service (`showup/agents/structure/contact_service.py`)

### Testing
- [x] Integration test with FakeStructureLLM (7 tests, 130 total passing):
  - topic created with correct label from LLM decision
  - message linked to topic in message_topics
  - threads_updated contains expected thread_id
  - topic_deduplication: 2 messages in same thread → 1 topic, 2 message_topic rows
  - contacts_upserted: 3 unique senders → 3 contacts
  - body_previews present for all messages
  - multi-user RLS isolation: user_b cannot see user_a's topics
- [x] Swap FakeStructureLLM → real LLM (Ollama + Gemini, not Claude API — see notes)
- [x] Re-run fixture scenarios with real LLM
- [x] Assert real LLM output matches `expected_llm_decisions` in each fixture (topic labels, categories)
- [x] StructureGraph stable with real LLM before proceeding to Stage 5

## Key Files
- `showup/agents/structure/graph.py` — StructureGraph definition
- `showup/agents/structure/nodes.py` — node functions
- `showup/agents/structure/topic_service.py`
- `showup/agents/structure/contact_service.py`
- `showup/agents/shared/embedding_service.py`
- `showup/agents/structure/fake_llms.py` — FakeStructureLLM + StructureDecision
- `showup/agents/structure/real_llms.py` — GeminiStructureLLM + OllamaStructureLLM
- `showup/agents/structure/prompts/` — system.md + decide.md

## Notes
- FakeStructureLLM is swapped by changing the LLM factory, not by modifying graph code
- LLM factory: `get_structure_llm()` selects backend via `STRUCTURE_LLM=fake|gemini|ollama` env var
- Real LLM used: Ollama (cloud via OLLAMA_API_KEY) + Gemini (via GEMINI_API_KEY) — Claude API not used
- Fixture verification: assertions are looser for real LLMs — `action_category` exact match, `topic_label` non-empty, `urgency_score` directional (high/low) rather than exact value
- Fake LLMs split per graph: `structure/fake_llms.py`, `context/fake_llms.py`, `session/fake_llms.py` — no shared fake_llms module
- Topic deduplication: similarity threshold ~0.92 cosine distance (tune during this stage)
- `StructureState` is defined in `nodes.py` (not `graph.py`) to avoid circular imports

## Design decisions made during implementation
- `CAST(:embedding AS vector)` instead of `:embedding::vector` — asyncpg's parameter parser confuses `::` PostgreSQL cast with the named parameter delimiter when they appear consecutively
- Vector similarity search skipped in Stage 4 stub: random vectors produce meaningless cosine distances and would cause false topic matches. Exact-match on normalised label handles deduplication correctly for FakeStructureLLM (which always returns the same label within a scenario)
- Session + LLM injected via closures in `build_structure_graph` — keeps state dict clean and avoids threading DB connection through LangGraph state (which would cause serialisation issues in Stage 7 checkpointing)
- `store_body_previews` node is intentionally a no-op: body_preview is written at ingestion time by sync_runner. The node exists as a placeholder for Stage 6 when ContextGraph will fetch body_full for actionable topics
