# Stage 4: StructureGraph — fake then real LLM

## Goal
Build the StructureGraph that organises ingested messages into threads and topics. Verify with FakeStructureLLM first, then swap to real Claude and verify output matches fixtures.

## Checklist

### Graph Implementation
- [ ] `StructureState` TypedDict:
  ```python
  class StructureState(TypedDict):
      user_id: str
      new_messages: list[NormalizedMessage]
      threads_updated: list[str]
      topics_assigned: list[str]
      contacts_upserted: list[str]
  ```
- [ ] StructureGraph nodes:
  - `reconstruct_threads` — group messages by thread_id, link in DB
  - `assign_topics` — call topic service + FakeStructureLLM to assign/create topics
  - `upsert_contacts` — create or update contact record for each new sender
  - `store_body_previews` — ensure body_preview written for all new messages

### Supporting Services
- [ ] Topic service (`showup/agents/structure/topic_service.py`):
  - Normalise subject line (strip Re:/Fwd: prefixes, lowercase)
  - Vector similarity search against existing topic_embeddings (cosine distance < threshold → reuse)
  - Create new topic + embedding if no match
- [ ] Embedding service (`showup/agents/shared/embedding_service.py`):
  - Generate `vector(1536)` for a topic label string
  - Stub implementation for now (random vector) — real embeddings in Stage 9
- [ ] Contact upsert service (`showup/agents/structure/contact_service.py`)

### Testing
- [ ] Integration test with FakeStructureLLM:
  - Run all fixture scenarios through StructureGraph
  - Assert: correct threads created, correct topics assigned, contacts upserted, body_previews written
- [ ] Swap FakeStructureLLM → real LLM (Claude via Anthropic API)
- [ ] Re-run fixture scenarios with real LLM
- [ ] Assert real LLM output matches `expected_llm_decisions` in each fixture (topic labels, categories)
- [ ] StructureGraph stable with real LLM before proceeding to Stage 5

## Key Files
- `showup/agents/structure/graph.py` — StructureGraph definition
- `showup/agents/structure/nodes.py` — node functions
- `showup/agents/structure/topic_service.py`
- `showup/agents/structure/contact_service.py`
- `showup/agents/shared/embedding_service.py`
- `showup/agents/shared/fake_llms.py` — FakeStructureLLM (already created in Stage 2)

## Notes
- FakeStructureLLM is swapped by changing the LLM factory, not by modifying graph code
- LLM factory: `get_structure_llm()` returns FakeStructureLLM or real Claude based on config flag
- Fixture verification: real LLM output must produce the same `topics_assigned` and `action_category` as fixtures — exact wording may differ, semantic match is acceptable
- Topic deduplication: similarity threshold ~0.92 cosine distance (tune during this stage)
