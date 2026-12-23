# Wanger Architect — Staging Operations Runbook

## 1. Service health

The FastAPI service exposes two unauthenticated operational endpoints:
- `GET /api/v1/health`: liveness only. A 200 response means the process can answer HTTP requests; it does not prove dependencies are ready.
- `GET /api/v1/ready`: readiness. A 200 response means PostgreSQL and Redis responded to a lightweight check. A 503 response means at least one dependency is unavailable.

Render's staging health check uses `/api/v1/health` (liveness only) so a transient database/cache outage does not cause the platform to restart a healthy API process. Use `/api/v1/ready` separately as the dependency readiness and release-acceptance gate.

## 2. Request correlation and log safety

Each request receives an `X-Request-ID` response header:
- A supplied request ID is preserved only when it matches 1–64 ASCII letters, digits, dots, underscores or hyphens.
- Missing or invalid values are replaced with a cryptographically random 32-character hexadecimal ID.
- Completion logs include request ID, HTTP method, path, status code and duration in milliseconds.
- Query strings and request bodies are not included in access logs.

The redaction filter masks Authorization bearer credentials, access/refresh/ID tokens, Telegram bot tokens and webhook secret headers, Telegram initData, Google credentials, cookies, passwords, API/proxy keys and common token query parameters.

Never log request headers wholesale, cookies, webhook bodies, ID tokens, initData, refresh tokens, database URLs, or provider credentials. Use the response `X-Request-ID` when investigating a report.

## 3. PostgreSQL backup

Use a dedicated staging-only database and a trusted machine with PostgreSQL 16 client tools. Obtain connection components from the provider's secret dashboard; do not paste a database URL into chat or a GitHub issue.

Set the following environment variables in a private shell or secret manager:
- `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`
- `PGSSLMODE=require`

Create a custom-format dump:
```bash
umask 077
pg_dump --format=custom --no-owner --no-acl --file "wanger-architect-staging-$(date -u +%Y%m%dT%H%M%SZ).dump"
sha256sum wanger-architect-staging-*.dump
```

Store the dump and checksum in an access-controlled location separate from the database provider. Do not commit dumps, checksums containing private identifiers, or connection configuration to Git. Keep staging backups only as long as needed for the test cycle; never put production data in this staging backup path.

## 4. Restore verification

Never test restoration by overwriting the active staging database. Create a separate temporary restore database or isolated Neon branch, and set the `PG*` variables to that target. Use `PGPASSWORD` through a protected environment or secret injection; do not put a password-bearing URI in command arguments.

Verify the dump checksum, then restore:
```bash
# Set PGHOST, PGPORT, PGUSER, PGPASSWORD, PGSSLMODE=require
# to the isolated restore target using protected environment injection.
export PGDATABASE="wanger_architect_restore"
pg_restore --exit-on-error --no-owner --no-acl --dbname="$PGDATABASE" "wanger-architect-staging.dump"
```

This uses libpq's standard `PG*` environment variables and keeps the password out of the process argument list.

After restore:
1. Run `alembic current` against the restored database using the same release artifact. Expected head at this baseline: `0007_ai_conversations`.
2. Confirm required tables and the Alembic version row exist.
3. Run a read-only smoke check against health/readiness and a small set of staging-only account/session records.
4. Run the application test suite against the isolated restore database only after confirming its fixtures are safe for that disposable target.
5. Record dump time, checksum, source/target environment labels, release commit, restore duration and pass/fail. Never record secrets or user data.

A successful `pg_dump` is not a successful backup test. Phase 2's backup/restore gate stays blocked until this restore procedure has actually been executed and verified.

## 5. Redis recovery

Redis is used for short-lived coordination, rate limits, Google OIDC nonces and Telegram webhook claims/deduplication. PostgreSQL remains the durable source of truth for users, identities, sessions, audit events and AI usage/conversations.

If staging Redis is flushed or unavailable:
- Authentication and rate-limited actions should fail closed while Redis is unavailable.
- Outstanding OIDC nonces become invalid; users must start sign-in again.
- Rate-limit counters reset.
- In-progress webhook claims may expire and be retried.
- Completed Telegram deduplication keys may be lost, so an old update could be processed again after a total Redis data loss. Staging acceptance must therefore include idempotency/replay observation and must not treat Redis as durable delivery storage.

Do not store durable user data only in Redis. Do not configure Render Free Key Value for this service.

## 6. Monitoring and alerting

Until live providers are connected, only the following code-level observability is prepared:
- Render health/readiness endpoint configuration.
- Request IDs and request completion logs.
- Secret redaction in application logs.
- Provider dashboards for Neon compute/storage/transfer, Upstash commands/bandwidth, Cloudflare Pages Function usage and Render service usage once provisioned.

Before Phase 2 can pass:
- Confirm health checks report unhealthy when PostgreSQL or Redis is unavailable.
- Confirm a request ID can be traced from browser response to backend log.
- Configure provider quota/usage notifications where available.
- Configure at least one operational alert route for a failed health check or repeated dependency outage.
- Trigger a test alert and verify it reaches the intended recipient.
- Document the operator who receives alerts and the first recovery action.

No alert route or live monitoring dashboard has been configured yet. Do not claim monitoring acceptance from the presence of a health endpoint alone.

## 7. Release and incident boundaries

- Staging resources must be isolated and use free tiers only.
- Do not add a payment method, paid trial, auto-upgrade or paid resource.
- Do not use production OAuth clients, Telegram bots, databases or user data.
- Do not register or change a production Telegram webhook.
- Do not run destructive migrations, database restores or Redis flushes against any production system.
- Keep the Render staging service auto-deploy disabled; deploy only after reviewing the exact commit and environment settings.
- Keep AI disabled.
- Record all manual acceptance outcomes in `docs/PHASE_2_STAGING_READINESS.md`.


## 8. Required staging URL and secret validation

Before entering provider values, verify:
- `DATABASE_URL` uses SQLAlchemy's async driver form `postgresql+asyncpg://` and the provider's required TLS parameters.
- `REDIS_URL` uses `rediss://`; do not use plaintext Redis on a public network.
- `CORS_ORIGINS` is the exact Pages HTTPS origin, with no wildcard, path, credentials, query or fragment.
- `APP_SECRET_KEY` and `PAGES_PROXY_SECRET` are independently generated values and are never reused.
- `API_PROXY_SECRET` in Cloudflare exactly matches the Render `PAGES_PROXY_SECRET`; enter both only in their provider secret stores.

The application rejects invalid staging/production configuration at startup. Do not bypass these checks with dummy values to make a deployment appear healthy.


## 9. Automated encrypted backup and isolated restore

The repository now provides:
- `bash scripts/backup_postgres.sh`: custom-format `pg_dump`, GPG AES-256 encryption, SHA-256 sidecar and restrictive file permissions.
- `bash scripts/restore_postgres.sh <backup.dump.gpg> <backup.dump.gpg.sha256>`: checksum verification, staging-only guard, explicit confirmation, empty-database check and fail-fast `pg_restore`.

Set `BACKUP_ENVIRONMENT=staging` and `RESTORE_ENVIRONMENT=staging`; restore additionally requires `RESTORE_TARGET_LABEL=isolated-staging`, a target database ending in `_restore`, and `RESTORE_CONFIRM=RESTORE_TO_EMPTY_STAGING_DATABASE`. Store the passphrase separately from the encrypted backup. Never restore over the active database. CI verifies the scripts against disposable PostgreSQL data; live provider backup retention and recovery are still separate acceptance gates.

## 10. Synthetic monitoring and alerting automation

The `Staging synthetic monitor` GitHub Actions workflow runs every 15 minutes only after repository variable `STAGING_BASE_URL` is configured. The origin must be HTTPS and its hostname must contain `staging`. It checks `/api/v1/health` and `/api/v1/ready`, records response time and request ID, and fails the workflow on a non-200 response. Optional `OPERATIONS_ALERT_WEBHOOK_URL` secret receives a generic JSON text alert. Trigger a controlled failure and verify delivery before treating this as an operational alert route.

## 11. Bounded load and security scans

The manual `Bounded staging load test` workflow uses k6 with at most five virtual users for 120 seconds and requires the typed staging-only confirmation. Do not target production or run it before checking free-tier quotas. CodeQL security-extended analysis scans Python and JavaScript/TypeScript on pushes, pull requests and weekly schedule. Existing CI continues to run dependency audits and application tests.

Phase I status and external acceptance gates are tracked in `docs/PHASE_I_PROGRESS.md` and `docs/PHASE_I_ACCEPTANCE.md`.
