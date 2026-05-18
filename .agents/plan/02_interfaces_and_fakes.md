# Stage 2: Interfaces + Fake Implementations

## Goal
Define the connector and action interfaces, implement fake versions backed by fixture JSON files, and create the fixture library that all subsequent stages test against. No graphs yet — just the building blocks.

## Checklist
- [x] `BaseConnector` abstract class
  - `fetch(since: datetime) -> list[RawItem]` — single method, returns tagged items
  - `send(payload: dict) -> None`
  - `refresh_credentials() -> None`
- [x] `RawItem` tagged wrapper — `source` (connector name) + `kind` (message/event/task/…) + `payload`
  - Extensible: adding Notion/Jira/GitHub means new `RawPayload` subtypes and new `kind` values; connector interface unchanged
- [x] `RawMessage` and `RawEvent` payload dataclasses
- [x] `BaseAction` abstract class
  - `execute(payload: dict) -> ActionResult`
  - `validate(payload: dict) -> bool`
- [x] `ActionResult` dataclass — `success: bool`, `detail: str`
- [x] `FakeGmailConnector` — returns `RawItem(source="gmail", kind="message")` from fixture JSON
- [x] `FakeCalendarConnector` — returns `RawItem(source="google_calendar", kind="event")` from fixture JSON
- [x] `FakeStructureLLM` — fixture lookup keyed by scenario name; returns `StructureDecision`
- [x] `FakeContextLLM` stub — raises `NotImplementedError` until Stage 6
- [x] `FakeSessionLLM` stub — raises `NotImplementedError` until Stage 7
- [x] Fixture JSON files (`tests/integration/fixtures/`):
  - `needs_reply.json`
  - `needs_summary.json`
  - `needs_delegation.json`
  - `fyi.json`
  - `topic_deduplication.json`
  - `multi_user_isolation.json`
  - `session_approve.json`
  - `session_skip.json`
- [x] Each fixture includes: `scenario`, `input_messages`, `input_events`, `expected_llm_decisions`, `expected_db_state`
- [x] Unit tests: `BaseConnector` / `BaseAction` interface contract (abstract enforcement)
- [x] Unit tests: `FakeGmailConnector` / `FakeCalendarConnector` — parametrized over all scenarios, every field compared to fixture JSON dynamically
- [x] Unit tests: fixture schema validation — parametrized over all `.json` files, checks required fields, unique IDs, valid `action_category` enum, `urgency_score` in 1–10
- [x] Unit tests: LLM stub tests — `FakeContextLLM` and `FakeSessionLLM` raise `NotImplementedError` with stage hint

## Design decisions made during implementation
- `BaseConnector.fetch()` returns `list[RawItem]` instead of separate `fetch_messages()` / `fetch_events()` methods — graph dispatches by `item.kind`, not by connector type. Supports Notion, Jira, GitHub without interface changes.
- Per-scenario connector unit tests removed — they were testing JSON parsing. Real pipeline assertions (fixture data → DB state) belong in Stage 3 integration tests.
- `FakeStructureLLM` decision logic not unit-tested — it's a test double, not a subject. Its output is validated in Stage 4 pipeline tests.

## Fixture Format
```json
{
  "scenario": "needs_reply",
  "input_messages": [
    {
      "external_id": "msg_001",
      "thread_id": "thread_001",
      "sender_email": "boss@company.com",
      "subject": "Q3 budget review",
      "body_preview": "Can you send me the updated numbers by EOD?",
      "received_at": "2026-03-01T09:00:00Z"
    }
  ],
  "input_events": [],
  "expected_llm_decisions": {
    "topic_label": "Q3 Budget Review",
    "action_category": "needs_reply",
    "urgency_score": 8
  },
  "expected_db_state": {
    "topics_created": ["Q3 Budget Review"],
    "actions_proposed": 1,
    "action_status": "proposed"
  }
}
```

## Key Files
- `showup/connectors/base.py` — `BaseConnector`, `RawItem`, `RawMessage`, `RawEvent`
- `showup/connectors/stubs/fake_gmail.py` — `FakeGmailConnector`
- `showup/connectors/stubs/fake_calendar.py` — `FakeCalendarConnector`
- `showup/actions/base.py` — `BaseAction`, `ActionResult`
- `showup/agents/shared/fake_llms.py` — `FakeStructureLLM`, `FakeContextLLM` stub, `FakeSessionLLM` stub
- `tests/integration/fixtures/*.json` — 8 scenario fixtures
- `tests/unit/test_connectors.py` — interface contracts + parametrized connector behaviour
- `tests/unit/test_fixtures.py` — parametrized fixture schema validation
- `tests/unit/test_actions.py` — `BaseAction` interface + `ActionResult`
- `tests/unit/test_fake_llms.py` — LLM stub tests

## Notes
- Fixtures are the source of truth for integration tests through Stage 8.
- `expected_llm_decisions` and `expected_db_state` are asserted in Stage 3/4 pipeline tests, not here.
- `FakeContextLLM` and `FakeSessionLLM` filled in Stages 6 and 7 respectively.
