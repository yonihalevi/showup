# Stage 13: Production Deployment

## Goal
Deploy to a separate production environment. Promote the verified staging image. Harden secrets management.

## Checklist
- [ ] Supabase production project (separate from staging):
  - Fresh PostgreSQL instance
  - Run migrations
  - Google OAuth2 configured
  - All secrets in Supabase Vault
- [ ] Fly.io production app (separate from staging app):
  - Same Docker image as staging (promoted, not rebuilt)
  - Production environment variables
  - Auto-scaling configured
- [ ] Promote staging image to production via GitHub Actions:
  - Manual trigger (not automatic) — production deploys are deliberate
  - Smoke test runs against production after deploy
- [ ] Custom domain + TLS (Fly.io handles TLS termination)
- [ ] Monitoring: Fly.io metrics + Supabase dashboard
- [ ] Runbook: how to roll back a bad deploy

## Key Files
- `.github/workflows/deploy_production.yml` — manual production deploy workflow
- `fly.production.toml` — production-specific Fly.io config

## Notes
- Production deploy is manual trigger — no automatic promotion from staging
- Staging and production use separate Supabase projects (separate DBs, separate auth)
- Same Docker image promoted from staging → no rebuild = no drift
- Rollback: Fly.io `fly releases rollback` to previous image version
