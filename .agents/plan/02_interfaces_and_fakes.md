# Stage 2: Interfaces + Fake Implementations

## Goal
Define the connector and action interfaces, implement fake versions backed by fixture JSON files, and create the fixture library that all subsequent stages test against. No graphs yet — just the building blocks.

## Checklist
- [ ] `BaseConnector` abstract class
  - `fetch_messages(since: datetime) -> list[RawMessage]`
  - `fetch_events(since: datetime) -> list[RawEvent]`
  - `send_message(payload: dict) -> None`
  - `refresh_credentials() -> None`
- [ ] `BaseAction` abstract class
  - `execute(payload: dict) -> ActionResult`
  - `validate(payload: dict) -> bool`
- [ ] `FakeGmailConnector` — returns fixture messages from JSON, implements BaseConnector
- [ ] `FakeCalendarConnector` — returns fixture events from JSON, implements BaseConnector
- [ ] `FakeStructureLLM` — fixture lookup table keyed by scenario name; returns hardcoded topic + thread decisions
- [ ] Fixture JSON files (`tests/integration/fixtures/`):
  - `needs_reply.json`
  - `needs_summary.json`
  - `needs_delegation.json`
  - `fyi.json`
  - `topic_deduplication.json`
  - `multi_user_isolation.json`
  - `session_approve.json`
  - `session_skip.json`
- [ ] Each fixture includes: `input_messages`, `expected_llm_decisions`, `expected_db_state`
- [ ] Unit tests: BaseConnector/BaseAction interface contract tests
- [ ] Unit tests: FakeStructureLLM returns correct fixture output for each scenario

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
- `showup/connectors/base.py` — BaseConnector
- `showup/connectors/stubs/fake_gmail.py` — FakeGmailConnector
- `showup/connectors/stubs/fake_calendar.py` — FakeCalendarConnector
- `showup/actions/base.py` — BaseAction
- `showup/agents/shared/fake_llms.py` — FakeStructureLLM (+ FakeContextLLM, FakeSessionLLM stubs)
- `tests/integration/fixtures/*.json` — all scenario fixtures

## Notes
- FakeStructureLLM is a dict lookup: `scenario_name → response`. Not a real LLM call.
- Fixtures are the source of truth for all integration tests through Stage 8.
- FakeContextLLM and FakeSessionLLM can be stubbed here (raise NotImplementedError) and filled in Stages 6 and 7.
