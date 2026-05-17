# Stage 9: Real Connectors + Auth

## Goal
Connect to real Google APIs. Implement OAuth2 flow, encrypt tokens at rest, and swap fake connectors for real ones. Verify real Gmail data flows through the pipeline correctly.

## Checklist

### Auth
- [ ] Supabase Auth setup (Google OAuth2, Gmail + Calendar scopes)
- [ ] OAuth token encryption at rest (Fernet key from env)
  - `encrypt_credentials(token_dict) → str` stored in connector_credentials.encrypted_credentials
  - `decrypt_credentials(encrypted_str) → dict`
- [ ] FastAPI RLS injection dependency:
  ```python
  async def get_rls_session(token: JWT) -> AsyncSession:
      async with rls_context(session, token.sub):
          yield session
  ```
- [ ] JWT validation middleware (Supabase JWT → user_id)

### Real Connectors
- [ ] `GmailConnector` (implements BaseConnector):
  - Delta sync via `historyId` — only fetch messages since last cursor
  - `fetch_messages()` — returns body_preview only (first 500 chars)
  - `send_message()` — calls Gmail API to send email
  - `refresh_credentials()` — uses refresh_token to get new access_token, re-encrypts
- [ ] `CalendarConnector` (implements BaseConnector):
  - Delta sync via `syncToken`
  - `fetch_events()` — returns event metadata + attendees
- [ ] Stub connectors (raise ConnectorNotAvailable):
  - `SlackConnector`
  - `JiraConnector`
- [ ] Swap FakeGmailConnector → GmailConnector in sync runner (via connector registry)

### Testing
- [ ] Unit tests: credential encryption/decryption round-trip
- [ ] Smoke test with real Gmail account:
  - OAuth flow completes, tokens stored encrypted
  - Sync runs, messages appear in DB with correct body_preview
  - StructureGraph runs, threads + topics created from real data
  - Verify no body_full written at ingestion (NULL)

## Key Files
- `showup/connectors/gmail/connector.py` — GmailConnector
- `showup/connectors/calendar/connector.py` — CalendarConnector
- `showup/security/encryption.py` — Fernet encrypt/decrypt
- `showup/security/jwt.py` — JWT validation
- `showup/api/dependencies.py` — FastAPI RLS dependency

## Notes
- Gmail historyId: stored in sync_state.cursor per user
- Token refresh: check expiry before each sync; refresh proactively if < 5 min remaining
- `ConnectorNotAvailable` stub connectors allow graceful degradation — no crash if Slack not connected
- This stage introduces real external API calls — rate limiting considerations begin here
