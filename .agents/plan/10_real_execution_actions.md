# Stage 10: Real Execution Actions

## Goal
Replace fake action executors with real API calls. Complete the end-to-end loop: real inbox → real structure → real context → real draft → approve → email actually sent.

## Checklist
- [ ] `SendEmailAction` (implements BaseAction):
  - `execute()` — calls GmailConnector.send_message() with final_payload
  - `validate()` — required fields: to, subject, body
  - On success: update action status=executed, write audit_log
  - On failure: update status=failed, write audit_log with error detail
- [ ] `CreateEventAction` (implements BaseAction):
  - `execute()` — calls CalendarConnector.create_event()
  - `validate()` — required fields: title, start_time, end_time, attendees
- [ ] Stub actions (raise ActionNotAvailable):
  - `PostSlackAction`
  - `UpdateJiraAction`
- [ ] Swap fake actions → real actions in executor registry
- [ ] End-to-end integration test with real Google account:
  1. Real Gmail inbox synced
  2. StructureGraph + ContextGraph produce actions
  3. SessionGraph presents draft
  4. Approve → email sent via Gmail API
  5. Confirm delivery (check sent folder)

## Key Files
- `showup/actions/send_email.py` — SendEmailAction
- `showup/actions/create_event.py` — CreateEventAction
- `showup/actions/executor.py` — updated registry

## Notes
- Use a test Gmail account (not production inbox) for the end-to-end test
- `final_payload` used for execution if user edited; `proposed_payload` used otherwise
- Audit log entry written regardless of success/failure
- `PostSlackAction` and `UpdateJiraAction` stubs allow graceful degradation
