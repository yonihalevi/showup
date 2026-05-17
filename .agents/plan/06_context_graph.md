# Stage 6: ContextGraph — fake then real LLM

## Goal
Build the ContextGraph that runs nightly, refreshes topic_state summaries, and writes proposed actions via TriageSubgraph. Verify with FakeContextLLM, then swap to real Claude.

## Checklist

### Graph Implementation
- [ ] `ContextState` TypedDict:
  ```python
  class ContextState(TypedDict):
      user_id: str
      topics_processed: list[str]
      actions_proposed: list[str]
      contacts_prioritised: list[str]
  ```
- [ ] ContextGraph nodes:
  - `fetch_active_topics` — query topics with recent message activity
  - `fetch_recent_messages` — get new messages per topic since last context run
  - `fetch_full_bodies` — call connector to get body_full for actionable messages; write to DB
  - `update_topic_state` — FakeContextLLM: refresh summary + open_items for each topic
  - `update_contact_priorities` — adjust priority_level based on interaction frequency + recency

### TriageSubgraph (inside ContextGraph)
- [ ] TriageSubgraph nodes:
  - `score_urgency` — FakeContextLLM: assign urgency_score (1–10) per message/topic
  - `classify_action` — FakeContextLLM: assign category (needs_reply, needs_summary, needs_delegation, fyi)
  - `write_proposed_actions` — write to actions table with status=proposed

### FakeContextLLM
- [ ] `FakeContextLLM` — fixture lookup table:
  - Input: scenario name + topic label
  - Output: `{summary, open_items, urgency_score, action_category}`
  - Keyed by fixture scenario from Stage 2

### Testing
- [ ] Integration tests with FakeContextLLM:
  - All fixture scenarios → correct topic_state summaries written
  - Correct actions proposed with correct urgency and category
  - Contact priorities updated
- [ ] Swap FakeContextLLM → real LLM (Claude)
- [ ] Re-run fixture scenarios with real LLM
- [ ] Verify topic_state summaries are coherent; action categories match fixture expectations
- [ ] ContextGraph stable with real LLM before proceeding

## Key Files
- `showup/agents/context/graph.py` — ContextGraph definition
- `showup/agents/context/nodes.py` — node functions
- `showup/agents/context/triage_subgraph.py` — TriageSubgraph
- `showup/agents/shared/fake_llms.py` — FakeContextLLM (fill in stub from Stage 2)

## Notes
- ContextGraph runs nightly via APScheduler — one run per active user
- `fetch_full_bodies` writes body_full only for messages classified as actionable — keeps DB lean
- TriageSubgraph runs inside ContextGraph as a compiled subgraph, not a separate scheduler job
- LLM factory: `get_context_llm()` — swap point between fake and real
