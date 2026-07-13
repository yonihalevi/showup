# Everything is clean. Here's what was done:

  ## Plan files updated:
  - 05b_real_gmail_connector.md — new stage documenting all decisions
  - 06_context_graph.md — LLM backends corrected to Gemini + Ollama, fake_llms path
   corrected

  ## Implementation:
  - showup/connectors/gmail/connector.py — GmailConnector with fetch(), send()
  stub, refresh_credentials(). All Google API calls run in a thread pool via
  asyncio.to_thread.
  - showup/connectors/gmail/factory.py — get_gmail_connectors() reads env and
  returns one connector per configured account.
  - scripts/gmail_auth.py — one-time browser OAuth flow, prints the refresh token
  to paste into .env.
  - .env.example — documented all Gmail env vars.

  ## To connect your personal Gmail:
  1. Go to Google Cloud Console, create a project, enable Gmail API, create OAuth
  2.0 credentials (Desktop app type)
  2. Add GMAIL_CLIENT_ID and GMAIL_CLIENT_SECRET to your .env
  3. Run uv run python scripts/gmail_auth.py — browser opens, you authenticate, it
  prints your refresh token
  4. Add GMAIL_PERSONAL_REFRESH_TOKEN=<token> to .env
