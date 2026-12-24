# Wanger Architect — Infrastructure Operations

## Environments and hosting

- Development: local Docker Compose only.
- CI simulation: disposable PostgreSQL/Redis service containers plus the built Docker API image. This is not a public staging environment.
- Staging candidate: Cloudflare Pages + Pages Functions, Render Free Frankfurt API, Neon Free PostgreSQL and Upstash Free Redis.
- Production: not provisioned or approved by this runbook.

### Connected provider inventory (24 December 2026)

The connected Render workspace currently contains the unrelated `Wanger-sec` web service plus two Wanger Architect staging data stores:

- `wanger-architect-staging-db`: Free PostgreSQL 18 in Frankfurt, status `available`, created 23 December 2026 and expires 22 January 2027. Free Postgres has no managed backups and is deleted after its expiry/grace period unless upgraded. Never upgrade it under the no-paid-resource rule.
- `wanger-architect-staging-kv`: Free Key Value in Frankfurt, status `available`, persistence `off`. Its contents are lost on restart or maintenance.
- No Wanger Architect API service, Cloudflare Pages project, approved Render Blueprint, external object store, or provider alert route exists yet.

The database IP allowlist is empty. A provider-side read-only SQL probe was refused because the connection source is not allowlisted; no allowlist change was made. Metrics were available and showed no sustained active connections in the inspected period. The datastores are isolated staging candidates only, not a deployed application or durable recovery system.

For the temporary Render staging candidate only, `STAGING_ALLOW_PRIVATE_REDIS_URL=true` accepts a `redis://red-*` internal URL on port 6379, because Render private-network datastore URLs use `redis://`. This opt-in is staging-only; Production continues to require `rediss://`. `STAGING_ALLOW_EPHEMERAL_FILE_STORAGE=true` permits local file storage only in staging for synthetic test data; it must never be enabled in Production or used for real user documents. Both flags default to false.

Keep browser and `/api/*` same-origin through the Pages Function so host-only HttpOnly refresh cookies and CSRF behavior stay first-party. Keep the Render upstream origin and proxy secret server-side. The Pages proxy and API must use independently generated, matching proxy credentials stored only in their respective provider secret stores.

Render Free can sleep, has ephemeral local disk and shares workspace instance-hours. It is temporary staging only. PostgreSQL is the durable source of truth; Redis is limited to ephemeral nonce/rate-limit/webhook coordination. Never store user files on Render local filesystem. Cloudflare R2's published free quota does not remove its subscription checkout/purchase requirement; do not activate it under the no-card rule until the account flow is verified and approved. Official references: https://developers.cloudflare.com/r2/get-started/ and https://developers.cloudflare.com/r2/api/tokens/.

## HTTPS and deployment

The manual `Deploy staging frontend` GitHub Actions workflow deploys only the `main` branch to the configured Cloudflare Pages project on the `staging` branch. The separate `Deploy staging API` workflow calls a Render deploy hook only after typed confirmation and validates the hook's service ID against `STAGING_RENDER_SERVICE_ID`. Configure `RENDER_STAGING_DEPLOY_HOOK` as a staging environment secret and `STAGING_RENDER_SERVICE_ID` as an environment variable after the Render service exists. Neither workflow creates provider resources. It requires the repository/environment variable `STAGING_PAGES_PROJECT` (name must contain `staging`), `STAGING_GOOGLE_CLIENT_ID`, and environment secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`. The operator must type `DEPLOY_WANGER_STAGING` to start it. Configure Pages Function runtime values `API_ORIGIN` and `API_PROXY_SECRET` directly in Cloudflare's secret settings; do not put them in the frontend build or GitHub variables. This workflow does not create the Pages project or configure its runtime secrets.

- Use provider-managed HTTPS/TLS on Cloudflare Pages and Render; verify the deployed certificate and redirects with a real browser and `curl -Iv`.
- Do not disable certificate validation.
- Keep Render health check on `/api/v1/health` (process liveness); check `/api/v1/ready` separately for database/cache readiness.
- Keep auto-deploy disabled for the staging API. Review exact commit, migration head and environment before manual deployment.
- Keep production deployment separate. Do not migrate production on application startup.
- Keep CSP Report-Only until Google and Telegram embedding have been verified against the actual origin.

## Independent worker and scheduler processes

The repository now provides separate process entrypoints backed by the PostgreSQL `background_jobs` table:

- `wanger-worker`: claims jobs with `FOR UPDATE SKIP LOCKED`; default concurrency is 2 and is bounded to 1–16.
- `wanger-scheduler`: enqueues hourly expired-AI-conversation cleanup jobs. The unique idempotency key makes multiple scheduler replicas safe for the same hour.
- The worker's allow-list currently includes only `maintenance.purge_expired_ai_conversations`. Other document/OCR/AI tasks must not be enqueued until their handlers are implemented and reviewed.
- Job payloads should contain only minimal identifiers and non-sensitive parameters. Never put document bytes, user text, access tokens, provider secrets or credentials in queue payloads.
- Each worker must use the same application image/commit and database schema as the API. Apply migrations deliberately before starting workers.
- Set worker concurrency based on database connection budget and memory. Keep the lease longer than the maximum handler timeout; current default lease is 300 seconds and handler timeout is lease minus 10 seconds.
- SIGINT/SIGTERM stops new claims and allows active handlers to finish. A crashed worker's lease is reclaimed; exhausted jobs are marked dead and require operator inspection/requeue policy.
- These entrypoints are source/CI functionality only until separately deployed and observed in the actual staging provider.

Example commands (after installing the project and applying migrations):

```bash
wanger-scheduler
wanger-worker
```

Run each as its own process/service. Do not start either process on the API web service command.

## Encrypted PostgreSQL backup

Install PostgreSQL client tools matching the database server's major version and GnuPG on a trusted operator machine. Create a private passphrase file outside the repository and restrict it to the operator:

```bash
umask 077
printf '%s' 'generate-a-long-random-passphrase-outside-chat' > "$HOME/.wanger-staging-backup-passphrase"
chmod 600 "$HOME/.wanger-staging-backup-passphrase"
```

Set `APP_ENV=staging`, `PGHOST`, `PGPORT`, `PGDATABASE` (must contain `staging`), `PGUSER` (a dedicated staging-only database role with no production privileges), `PGPASSWORD`, `PGSSLMODE=require`, `BACKUP_ENVIRONMENT=staging`, `BACKUP_DIR` (an encrypted backup destination outside the repository/provider), and `BACKUP_PASSPHRASE_FILE`. Then run:

```bash
bash scripts/backup_postgres.sh
```

The script writes a custom-format `.dump.gpg` encrypted with GPG AES-256 and a SHA-256 sidecar, applies restrictive file permissions and deletes the temporary plaintext dump. Store the passphrase separately from the encrypted artifacts. Configure retention and off-provider replication at the approved destination. A local file alone is not disaster recovery.

## Restore into a separate empty database

Never restore over the active database. Create a disposable database with a name ending in `_restore`, point the `PG*` variables to that database, and set:

- `APP_ENV=staging` and a target database named like `wanger_architect_staging_restore` (must contain `staging` and end in `_restore`); use a dedicated staging-only database role.
- `RESTORE_ENVIRONMENT=staging`
- `RESTORE_TARGET_LABEL=isolated-staging`
- `RESTORE_CONFIRM=RESTORE_TO_EMPTY_STAGING_DATABASE`
- `BACKUP_PASSPHRASE_FILE` to the separately protected passphrase file

Run:

```bash
bash scripts/restore_postgres.sh /secure/path/backup.dump.gpg /secure/path/backup.dump.gpg.sha256
```

The helper verifies checksum, requires an empty database, decrypts to a temporary file with restrictive permissions, runs `pg_restore --exit-on-error`, and removes the plaintext temporary file. Verify `alembic current`, application readiness, account/session counts and representative calculation records. Remove the disposable database and temporary artifacts after recording redacted evidence.

CI runs the same encryption/checksum/restore path against disposable data. This proves scripts and PostgreSQL toolchain; it does not prove a real provider snapshot, off-site retention or restoration of actual staging data. The currently provisioned Render Free database has no managed backups and the external query path is blocked by its empty IP allowlist; no live backup or restore has been executed.

## Monitoring and alerting

For application-level unhandled 500 errors, set `ERROR_ALERT_WEBHOOK_URL` as a Render staging environment secret and retain `ERROR_ALERT_MIN_INTERVAL_SECONDS=300` (allowed range 60–3600). The API sends a minimal generic alert with request ID, HTTP method and exception class only. It never sends exception text, request body, user identity, cookies or tokens. Alerts are rate-limited per API process; this is a notification aid, not a durable incident queue. Keep the synthetic availability alert secret separate as `OPERATIONS_ALERT_WEBHOOK_URL`.

Once a staging Pages origin exists, add repository variable `STAGING_BASE_URL`, for example `https://wanger-architect-staging.pages.dev`. Do not add a trailing path or use a production hostname. The scheduled GitHub Actions workflow runs every 15 minutes and checks:

- `GET /api/v1/health` for process liveness.
- `GET /api/v1/ready` for PostgreSQL and Redis readiness.

Each result records status, response latency and `X-Request-ID`. If either probe fails, the workflow fails and optionally sends a generic JSON `text` message to `OPERATIONS_ALERT_WEBHOOK_URL` (repository secret). Use a private Slack-compatible incoming webhook or a small relay that accepts this payload. Never put webhook URLs in variables, code or logs. Configure the recipient and test delivery before relying on alerts.

The monitor is deliberately skipped until `STAGING_BASE_URL` exists. A workflow file alone is not active monitoring.

## Bounded load test

The CI pipeline also executes a two-VU/four-second local k6 simulation against its disposable API container using a separate localhost-only flag. The manually triggered `Bounded staging load test` workflow uses k6 to probe liveness/readiness with at most five virtual users over 120 seconds. It enforces:

- HTTPS URL and hostname containing `staging`.
- Typed confirmation `I_APPROVE_STAGING_LOAD_TEST`.
- Less than 1% failed requests.
- p95 response time below 1.5 seconds.

Run it only against isolated staging after provider quotas and service status have been checked. It is a small smoke/stress baseline, not a capacity certification or a test of authenticated business workflows. Do not target production.

## Security and incident response

- CodeQL security-extended scans Python and JavaScript/TypeScript on pushes, PRs and weekly schedule.
- Gitleaks scans full Git history on pull requests, main pushes and weekly schedule.
- Trivy scans the built Docker image and fails on fixable HIGH/CRITICAL OS or library vulnerabilities.
- Existing CI runs `pip-audit` and `npm audit`, Ruff, Mypy, security-header checks and browser E2E.
- Keep secrets out of Git, logs, frontend `VITE_*` bundles, artifacts and support tickets.
- Keep `AI_ENABLED=false` and billing sandbox disabled in staging unless a separate controlled test explicitly requires them.
- Use request IDs to correlate reports; do not log bodies, cookies, initData or tokens.
- On health/readiness failure: inspect provider events and redacted logs, confirm DB/Redis status and quotas, roll back only the staging service to the last accepted deploy, and preserve the database unless a separately reviewed migration recovery is required.
- On secret exposure: revoke/rotate the affected staging secret in the provider dashboard, redeploy, and review access logs. Never paste the new value into chat.
- Stop on unexpected payment prompt, production credential/data exposure, proxy/CSRF bypass, cross-user access, backup checksum failure or restore mismatch.
