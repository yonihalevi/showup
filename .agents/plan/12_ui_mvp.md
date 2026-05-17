# Stage 12: UI (MVP)

## Goal
Build the Chainlit-based client UI. Dumb client — displays server-generated session content, captures decisions, posts them back.

## Checklist
- [ ] Chainlit app wired to session API:
  - Connects to `GET /session/start` on load
  - Opens SSE stream `GET /session/{id}/stream`
  - Renders each action + draft as it arrives
- [ ] 3-button approval widget per action:
  - **Approve** → POST `/session/{id}/respond` `{decision: "approve"}`
  - **Edit** → inline text editor → POST with `{decision: "edit", edited_payload: {...}}`
  - **Skip** → POST `{decision: "skip"}`
- [ ] Session agenda display:
  - Shows all proposed actions upfront (urgency-ordered)
  - Highlights current action
  - Marks approved/skipped as user moves through
- [ ] Local session cache:
  - Session agenda cached in browser localStorage on load
  - Client can display cached session if offline (read-only — no actions)
- [ ] Session complete screen: summary of what was approved/sent/skipped

## Key Files
- `showup/ui/app.py` — Chainlit app entry point
- `showup/ui/components/action_card.py` — action display + decision buttons
- `showup/ui/components/session_summary.py`

## Notes
- Client is intentionally dumb — no business logic, no DB, no LLM calls
- Session is pre-generated server-side before client connects — client just renders it
- Edit flow: client renders editable version of proposed_payload fields (subject, body, recipients)
- Offline: cached session is read-only; decisions require connectivity
