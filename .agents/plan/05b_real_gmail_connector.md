# Stage 5b: Real Gmail Connector (Dev Mode)

## Goal
Implement a real `GmailConnector` that reads from actual Gmail accounts using credentials stored in
`.env`. Provides end-to-end validation of the pipeline against real data. Integration tests
continue using `FakeGmailConnector` — this connector is for manual smoke-testing and e2e runs only.

## Decisions
- **Auth**: OAuth2 with refresh token stored in `.env`. One-time auth via `scripts/gmail_auth.py`.
  No browser interaction after first auth — silent token refresh on every sync.
- **Delta sync**: `since: datetime` converted to Gmail `after:{date}` query. Simpler than
  `historyId`; duplicates handled by `ON CONFLICT DO NOTHING` in sync_runner.
- **Multiple accounts**: personal + work, each with its own `connector_type` (`gmail_personal`,
  `gmail_work`) and separate `sync_state` cursor row. Shared OAuth app credentials.
- **body_preview**: Gmail `snippet` field (first ~100 chars, HTML stripped). Sufficient for Stage 6
  triage. `body_full` fetched in Stage 6 `fetch_full_bodies` node.
- **Integration tests**: always use `FakeGmailConnector`. Real connector is excluded from CI.
- **Production OAuth**: full encrypted DB token storage deferred to Stage 9.

## Checklist
- [x] `showup/connectors/gmail/connector.py` — `GmailConnector(connector_type, credentials)`
  - `fetch(since)` → list Gmail messages via `users.messages.list` + `users.messages.get`
  - `send(payload)` → `users.messages.send` (stub — raises NotImplementedError until Stage 10)
  - `refresh_credentials()` → silent token refresh via google-auth
- [x] `scripts/gmail_auth.py` — one-time CLI: opens browser → OAuth flow → prints refresh_token
- [x] `.env.example` — document `GMAIL_CLIENT_ID`, `GMAIL_CLIENT_SECRET`,
  `GMAIL_PERSONAL_REFRESH_TOKEN`, `GMAIL_WORK_REFRESH_TOKEN`
- [x] `showup/connectors/gmail/factory.py` — `get_gmail_connectors()` reads env, returns list

## Key Files
- `showup/connectors/gmail/connector.py`
- `showup/connectors/gmail/factory.py`
- `scripts/gmail_auth.py`

## Notes
- `connector_type` must match what is stored in `sync_state` — changing it resets the cursor
- First sync uses `after:{30 days ago}` when since == epoch (avoids pulling all history)
- All Gmail API calls are synchronous (google-api-python-client); wrapped in `asyncio.to_thread`
- `GMAIL_CLIENT_ID` / `GMAIL_CLIENT_SECRET` come from Google Cloud Console OAuth app
- Run `uv run python scripts/gmail_auth.py` once per account to get the refresh token
