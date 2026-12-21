# Staging Operations Runbook

This is an operator checklist for the isolated Wanger Architect staging environment. It does not authorize production operations or paid resources.

## Before deployment

1. Confirm Phase 1 has been merged to `main`.
2. Pin the exact Git SHA and verify required GitHub Actions checks.
3. Re-check provider terms, no-card eligibility, region and quota.
4. Confirm the intended staging workspace/resources and use staging-only credentials.
5. Confirm the backup destination and restore procedure before storing test data.

## Deploy

1. Provision isolated PostgreSQL and Redis resources.
2. Configure Render secrets from the Phase 2 acceptance matrix.
3. Deploy the approved `main` SHA to the Render API service.
4. Run `uv run alembic upgrade head` from the exact release image as an explicit migration step.
5. Verify `/api/v1/health` and `/api/v1/ready`.
6. Deploy frontend to Cloudflare Pages with empty `VITE_API_BASE_URL`, server-side `API_ORIGIN` and `API_PROXY_SECRET`.
7. Verify real proxy behavior and cookie headers before enabling Google or Telegram.

## Provider acceptance

Use the full matrix in `docs/PHASE_2_STAGING_ACCEPTANCE.md`. Start with proxy, cookie, CSRF and readiness checks. Configure Google and the dedicated Telegram test bot only after the public HTTPS origin exists. Do not configure production bots or OAuth clients.

## Logs and incident response

- Use provider logs/events and request IDs to correlate failures.
- Never log or paste Authorization, Cookie, ID token, refresh token, Telegram initData, bot token, database URL or proxy secret.
- On proxy/auth/webhook/migration/ownership failure, stop acceptance and retain only redacted evidence.
- Check quotas and provider suspension events; never add billing to recover a free resource.

## Backup and recovery

- Create an encrypted staging-only PostgreSQL export.
- Restore it to a separate empty staging database.
- Verify Alembic revision, readiness and representative integrity checks.
- Keep source database untouched during restore tests.
- If restore cannot be verified, backup/recovery remains a release blocker.

## Rollback

Roll back application code to the last accepted deploy. Do not automatically reverse database migrations. For destructive migration recovery, use a verified backup and restore to a new isolated database. Rotate staging-only secrets if exposure is suspected. Delete only resources created for this staging exercise.
