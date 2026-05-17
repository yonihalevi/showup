# Stage 7: SessionGraph — fake then real LLM

## Goal
Build the SessionGraph — the user-facing approval loop. Presents proposed actions, drafts responses, streams to the client via SSE, waits for user approval, then executes. Verify with FakeSessionLLM, then swap to real Claude.

## Checklist

### Graph Implementation
- [ ] `SessionState` TypedDict:
  ```python
  class SessionState(TypedDict):
      user_id: str
      session_id: str
      agenda: list[Action]
      current_action_id: str | None
      thread_context: list[NormalizedMessage]
      draft: str | None
      status: str  # active | paused | complete
  ```
- [ ] SessionGraph nodes:
  - `load_agenda` — fetch proposed actions ordered by urgency_score desc
  - `fetch_thread_context` — load full thread for current action's source topic
  - `draft_action` — FakeSessionLLM: generate reply/summary/delegation text
  - `present_to_user` — emit action + draft via SSE stream
  - `await_approval` — LangGraph interrupt (pauses graph, waits for resume signal)
  - `execute_action` — call action executor (FakeAction in this stage)
  - `mark_skipped` — update action status=skipped, move to next
  - `session_summary` — emit session complete event

### LangGraph Checkpointing
- [ ] PostgresSaver setup — stores graph state in `checkpoints` table
- [ ] Each session has a thread_id = `{user_id}:{session_id}`
- [ ] Resume: POST to approval endpoint → graph.invoke(resume_value, thread_id)

### API Endpoints
- [ ] `GET /session/start` — creates session, starts graph, returns session_id
- [ ] `GET /session/{id}/stream` — SSE stream of session events
- [ ] `POST /session/{id}/respond` — body: `{action_id, decision: approve|edit|skip, edited_payload?}`

### FakeSessionLLM
- [ ] `FakeSessionLLM` — fixture lookup:
  - Input: action category + contact name
  - Output: draft text (reply body, summary, delegation message)

### Testing
- [ ] Integration tests with FakeSessionLLM:
  - Approve flow: action proposed → approved → executed → status=executed
  - Skip flow: action → skipped → next action presented
  - Mid-session resume: graph interrupted → state saved → resumed with approval → continues
- [ ] Swap FakeSessionLLM → real LLM (Claude)
- [ ] Verify drafts are coherent and contextually appropriate for fixture scenarios
- [ ] SessionGraph stable with real LLM before proceeding

## Key Files
- `showup/agents/session/graph.py`
- `showup/agents/session/nodes.py`
- `showup/api/routers/session.py` — session endpoints
- `showup/agents/shared/fake_llms.py` — FakeSessionLLM (fill in stub from Stage 2)

## Notes
- SSE events: `{type: "action", payload: {...}}`, `{type: "draft", payload: "..."}`, `{type: "complete"}`
- LangGraph interrupt is the pause point — the graph is serialised to PostgresSaver between `present_to_user` and `execute_action`
- The client is dumb: it displays what the stream sends, posts the decision back — no state on client
- LLM factory: `get_session_llm()` — swap point between fake and real
