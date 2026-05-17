# Stage 8: Execution (fake actions)

## Goal
Complete the full pipeline end-to-end using fake action executors. Every approved action produces an audit log entry. This is the final stage before introducing real connectors.

## Checklist
- [ ] `FakeSendEmailAction` (implements BaseAction):
  - `execute()` — logs intent to stdout + audit_log, does not call Gmail API
  - `validate()` — checks required fields (to, subject, body)
- [ ] `FakeCreateEventAction` (implements BaseAction):
  - `execute()` — logs intent, does not call Calendar API
  - `validate()` — checks required fields (title, start_time, end_time, attendees)
- [ ] Action executor registry — maps action category → action class
- [ ] Audit log written on every action state change:
  - `proposed` → `approved` → `executed` (or `failed`)
  - Each transition = one INSERT into audit_log
- [ ] Integration tests:
  - Approve action → audit_log has two entries (approved + executed)
  - Skip action → audit_log has one entry (skipped)
  - Failed execution → status=failed, audit_log entry with error detail
  - audit_log is insert-only: verify UPDATE/DELETE raise permission error

## Full Pipeline Smoke Test
- [ ] Run all 8 fixture scenarios end-to-end:
  1. FakeGmailConnector → Sync runner → messages in DB
  2. StructureGraph (real LLM) → threads + topics + contacts
  3. ContextGraph (real LLM) → topic_state + proposed actions
  4. SessionGraph (real LLM) → drafts + approval
  5. FakeAction → executed + audit_log
- [ ] All fixtures pass without manual intervention

---
**Above this line: full pipeline proven with fake connectors + real LLM on all three graphs**

## Key Files
- `showup/actions/stubs/fake_send_email.py`
- `showup/actions/stubs/fake_create_event.py`
- `showup/actions/executor.py` — action executor registry + dispatch
- `showup/actions/base.py` — BaseAction (already from Stage 2)

## Notes
- This stage proves the pipeline is correct before touching real APIs
- Audit log immutability test: connect as `showup_app` role, attempt UPDATE → expect PermissionError
- The smoke test in this stage is the template for the automated post-deploy smoke test in Stage 11
