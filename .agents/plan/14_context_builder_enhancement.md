# Stage 14: Context Builder Enhancement (Post-MVP)

## Goal
Improve the quality and freshness of the personal context. Move from nightly batch runs to more frequent updates, infer user profile from behaviour, and replace polling with webhooks.

## Checklist
- [ ] ContextGraph frequency increase:
  - Run every few hours (not just nightly)
  - Configurable per user (power users can set hourly)
- [ ] Contact priority inference from interaction patterns:
  - Frequency of messages received/sent
  - Recency of last interaction
  - Response latency (how quickly user replied)
  - Update priority_level automatically (1–5 scale)
- [ ] user_profile inference from observed behaviour:
  - Communication style: formal/casual inferred from sent email tone
  - Delegation patterns: who user cc's on what topics
  - Role description: inferred from email signatures + contact titles
- [ ] Google Push Notifications (webhook ingestion):
  - Register Gmail watch via `users.watch` API
  - Receive push notifications to `POST /webhook/gmail`
  - Replace 15-min polling with event-driven sync
  - Polling kept as fallback if webhook registration fails
- [ ] Topic deduplication and merging:
  - Detect near-duplicate topics (cosine similarity > 0.95)
  - Propose merge to user or auto-merge if confidence high
  - Update message_topics join table on merge

## Key Files
- `showup/connectors/gmail/webhook.py` — Gmail push notification handler
- `showup/api/routers/webhooks.py` — webhook endpoints
- `showup/agents/context/profile_inference.py` — user_profile inference

## Notes
- Webhook registration expires after 7 days — need a renewal job in APScheduler
- Profile inference is additive — never overwrites explicit user settings
- Topic merging is irreversible (join table updated) — add confirmation step in SessionGraph
