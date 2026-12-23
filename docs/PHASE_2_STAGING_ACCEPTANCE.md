# Phase 2 — Staging and Operational Acceptance

Status: **prepared in source; not provisioned or provider-accepted**.

This phase creates an isolated, temporary staging environment for end-to-end acceptance. It is not production deployment, a security certification, or permission to incur charges. The repository currently has no approved staging hostname, OAuth client, Telegram test bot, database, Redis instance, object store, or deployed service.

## 1. Entry gates

Do not provision or connect providers until all are true:

- The Phase 1 PR stack is reviewed and merged to `main`; staging must not run a moving draft branch.
- The exact `main` commit to deploy is recorded.
- The operator has selected the Render workspace and confirmed the intended resources.
- Current provider terms, quotas, card requirements, region and deletion behavior have been checked again. Stop if a payment method, paid trial, paid resource, auto-upgrade or billing authorization is requested.
- A dedicated staging-only Google OAuth Web client and Telegram test bot are available. Never reuse production credentials.
- The operator can enter secrets directly in provider dashboards. Do not send secrets through chat, issues, PRs, logs or source control.

**Current Phase 1 dependency:** the former stacked implementation was consolidated and merged into `main` through Phase A PR #28. Phase 2 resources must use an exact reviewed `main` SHA, never a draft PR branch. The current Phase B account/access report records the remaining provider acceptance gates.

## 2. Intended topology

| Role | Candidate | Required boundary |
| --- | --- | --- |
| Browser UI and same-origin API gateway | Cloudflare Pages + Pages Functions | One HTTPS Pages origin; only `/api/*` uses the Function |
| FastAPI API and Telegram webhook | Render Web Service | Temporary staging only; public health route, no local durable state |
| PostgreSQL | Neon isolated staging project | Durable source of truth; no production data |
| Redis | Upstash isolated staging database | Non-durable coordination only; no production state |
| Object storage | Not selected | File/document acceptance remains blocked; never use Render ephemeral disk |

These are candidates, not provisioned resources or a guarantee of current free/no-card eligibility. Re-check the provider's actual signup and service terms before every creation. Do not add a payment method or accept a paid conversion.

The browser must use the Pages hostname for both static assets and `/api/*`. Do not deploy the browser at one unrelated `*.onrender.com` host and the API at another: that breaks the intended first-party refresh-cookie boundary. Keep the Render API origin server-side in the Pages Function.

## 3. Release identity and provenance

Record before every staging deploy:

- Git repository: `arazshirafkan/wanger-architect`
- Target branch: `main` only after Phase 1 merge
- Full backend/frontend Git commit SHA (same repository commit unless deliberately split)
- CI run URL and all required checks
- Deployment ID, timestamp, environment and operator
- Database migration revision before and after deployment

Never deploy a draft PR branch, unreviewed commit, or untraceable artifact to staging.

## 4. Environment configuration

Set values in the provider's server-side secret/configuration UI. The names below match the application settings; values are intentionally not supplied here.

### Render API service

Required for `APP_ENV=staging`:

| Variable | Requirement |
| --- | --- |
| `APP_ENV` | `staging` |
| `APP_NAME` | `Wanger Architect` |
| `APP_VERSION` | Release version or commit identifier |
| `LOG_LEVEL` | `INFO` initially; redact secrets |
| `API_PREFIX` | `/api/v1` |
| `DATABASE_URL` | Neon staging PostgreSQL URL using `postgresql+asyncpg://` |
| `REDIS_URL` | Upstash staging Redis TLS URL |
| `APP_SECRET_KEY` | Unique random secret, at least 32 characters |
| `PAGES_PROXY_SECRET` | Unique random secret, at least 32 characters; same value as Pages `API_PROXY_SECRET` |
| `GOOGLE_CLIENT_ID` | Dedicated staging Google OAuth Web client ID |
| `ADMIN_GOOGLE_SUBS` | Optional comma-separated verified Google `sub` allowlist; do not use email addresses |
| `TELEGRAM_BOT_TOKEN` | Dedicated staging test bot token |
| `TELEGRAM_WEBHOOK_SECRET` | Unique Telegram webhook secret, at least 32 characters |
| `TELEGRAM_MINI_APP_URL` | Exact public HTTPS Pages origin |
| `CORS_ORIGINS` | Exact Pages origin only; no wildcard |
| `SESSION_TTL_SECONDS` | Default `900`, unless acceptance requires otherwise |
| `REFRESH_TTL_SECONDS` | Default `2592000` |
| `TELEGRAM_INIT_DATA_MAX_AGE_SECONDS` | Default `300` |
| `AI_ENABLED` | `false`; no provider credential is required |
| `AI_MONTHLY_BUDGET_USD` | `0` while AI is disabled |

Do not set `AI_ENABLED=true`. No provider, price schedule or AI cost ceiling has been approved for staging.

Use the Render Blueprint's staging-only Docker command, which runs the idempotent `alembic upgrade head` before starting Uvicorn. Render Free has no pre-deploy command or SSH access, so this compromise is limited to one isolated staging instance with auto-deploy disabled; it is not the production migration strategy. Configure the platform health-check path as `/api/v1/health` (liveness only). The deeper readiness endpoint `/api/v1/ready` checks PostgreSQL plus Redis and must be tested separately for acceptance and monitoring. A dependency outage should not cause the platform to restart a healthy API process.

### Cloudflare Pages

| Variable | Where | Requirement |
| --- | --- | --- |
| `API_ORIGIN` | Pages Function runtime environment | HTTPS origin of the Render API, no path or trailing route |
| `API_PROXY_SECRET` | Pages Function secret | Exact same random value as Render `PAGES_PROXY_SECRET` |
| `VITE_API_BASE_URL` | Build-time public variable | Empty; browser must use same-origin `/api/*` |
| `VITE_GOOGLE_CLIENT_ID` | Build-time public variable | Public staging Web client ID only |

The Pages Function's `API_ORIGIN` and `API_PROXY_SECRET` must never be `VITE_*` variables. Never put secrets in frontend build variables, artifacts or source maps.

### Google OAuth

- Create a dedicated Web OAuth client for staging.
- Add the exact Pages HTTPS origin to Authorized JavaScript origins.
- Do not add broad wildcard origins.
- Use the matching client ID in both frontend public config and backend `GOOGLE_CLIENT_ID`.
- Verify issuer, audience, expiry and nonce checks against the live provider.
- Do not reuse the production OAuth client or authorize an unrelated preview hostname.

### Telegram

- Create a dedicated test bot with BotFather.
- Configure its Mini App URL to the exact Pages HTTPS origin.
- Set the matching test bot token and random webhook secret only in Render.
- Register the webhook at the Render service's `/telegram/webhook` endpoint with Telegram's `secret_token`.
- Verify the webhook URL and secret using Bot API status without printing the token or secret.
- Test update replay, in-progress retry, failed-handler retry and normal delivery.
- Do not modify any existing production Wanger bot or webhook.

## 5. Safe deployment order

1. Confirm Phase 1 is merged and the target `main` SHA is fixed.
2. Re-check no-card/free eligibility and workspace identity; stop if terms differ or billing is requested.
3. Create isolated staging-only Neon and Upstash resources. Record non-secret resource IDs and region. Do not import production data.
4. Review the existing Render Blueprint plan and create the Render API service only after Phase 1 is merged and the exact `main` SHA is pinned. Add required variables directly in the dashboard.
5. On the first staging start, the single-instance staging command runs `alembic upgrade head` before Uvicorn. Verify the migration revision and record it. This is a staging-only Render Free constraint; production must use a separate reviewed migration step.
6. Confirm `/api/v1/health` and `/api/v1/ready` return the expected status. A failed readiness check is a stop condition.
7. Create the Cloudflare Pages project from the same approved commit. Set the Function variables/secrets and leave `VITE_API_BASE_URL` empty.
8. Inspect the deployed Pages HTML and API responses. Confirm the Pages Function executes in the real provider runtime.
9. Only after the HTTPS origin exists, configure the dedicated Google OAuth client and test Telegram bot.
10. Run the acceptance matrix below. Save redacted evidence and request IDs only.
11. Keep AI disabled and file upload/document storage out of scope until their own providers and controls are accepted.
12. Delete staging resources when the acceptance exercise is complete if ongoing staging is not needed. Verify deletion and do not touch unrelated resources.

## 6. Provider/runtime acceptance matrix

### API, proxy and transport

- [ ] Browser loads only over HTTPS.
- [ ] Pages serves the frontend and same-origin `/api/*` requests.
- [ ] The actual Pages Function forwards path, query, method and body correctly.
- [ ] Missing/weak Pages secret fails closed.
- [ ] Direct Render `/api/*` requests without the proxy secret return 403.
- [ ] Health endpoint remains reachable by the platform health checker.
- [ ] Readiness returns success only when PostgreSQL and Redis are reachable.
- [ ] Proxy preserves each `Set-Cookie` header separately.
- [ ] Refresh cookie is HttpOnly, Secure, SameSite=Lax and scoped to the refresh route.
- [ ] CSRF cookie/header proof is validated; invalid or missing proof returns 403.
- [ ] Refresh rotates credentials; logout expires cookies and revokes the current session family.
- [ ] Upstream Render hostname and secrets are absent from browser-visible assets and response headers.
- [ ] API responses are not cached; security headers are present on actual Function responses.
- [ ] CSP remains Report-Only. Record browser violations; do not enforce it in this phase.

### Google and account identity

- [ ] Google sign-in works on the deployed HTTPS origin.
- [ ] Wrong audience, invalid signature, expired token, invalid issuer and replayed nonce are rejected.
- [ ] Account identity is based on verified Google `sub`, not email.
- [ ] A second login for the same Google subject resolves to the same Wanger account.
- [ ] No account is created or authenticated from an unverified email.
- [ ] Admin bootstrap, if used, is based on an explicitly verified `sub`; no email is accepted as an admin identifier.

### Telegram

- [ ] Webhook accepts the correct Telegram secret and rejects a missing/wrong secret.
- [ ] Test bot opens the Mini App at the exact HTTPS URL.
- [ ] Mini App requires both Google identity and valid Telegram initData.
- [ ] Stale, malformed, replayed or forged initData is rejected.
- [ ] Browser and Mini App resolve to the same Wanger account and data.
- [ ] Telegram update duplicate, processing, retry and completion paths behave correctly.
- [ ] A failed handler does not permanently acknowledge an update.
- [ ] No production bot token, webhook or channel is touched.

### Database, sessions and recovery

- [ ] Alembic upgrade completes from an empty staging database.
- [ ] Migration revision matches the release commit.
- [ ] PostgreSQL remains the source of truth for account/session state.
- [ ] Redis loss produces controlled failure for security-sensitive operations; no fail-open auth.
- [ ] One-device revoke does not revoke another device.
- [ ] Revoke-all invalidates all active session families.
- [ ] Backup export is created without exposing credentials or user data in logs.
- [ ] Backup is encrypted and stored outside the database provider.
- [ ] Restore is tested into a separate empty staging database.
- [ ] Restored schema/data integrity and application readiness are verified.
- [ ] Recovery steps, retention and deletion of backup copies are documented.

### Browser and user experience

- [ ] Browser login, refresh, reload and logout work in a clean browser profile.
- [ ] No access or refresh token is stored in localStorage/sessionStorage.
- [ ] Browser and Telegram Mini App work in Persian RTL and English LTR.
- [ ] Narrow mobile viewport, keyboard navigation, focus visibility and form errors are checked.
- [ ] CSP violations are recorded for Google scripts/fonts and Telegram Web embedding.
- [ ] Actual Telegram Web frame origin is inspected, not guessed.
- [ ] Calculation smoke tests use independently hand-checked examples.
- [ ] Cross-account and cross-channel ownership checks return 404 for non-owned records.

## 7. Backup and restore procedure

A backup is not accepted merely because a provider claims automated snapshots.

- Export a staging-only logical backup using the provider's supported PostgreSQL tooling.
- Encrypt the export before moving it outside the database account.
- Store it in an approved private location with restricted access; never commit it or upload it to a public issue.
- Record backup timestamp, database revision, artifact checksum, encryption method and retention expiry. Do not record credentials.
- Restore into a newly created isolated staging database, never over the source database.
- Run Alembic revision checks and application readiness, then perform a small set of account/session/calculation integrity checks.
- Delete the restored test database and temporary plaintext artifacts after evidence is recorded.
- If no approved private backup location is available, mark backup acceptance blocked. Do not claim disaster recovery.

## 8. Monitoring and operational checks

- Inspect provider deployment/build events and application logs after each deploy.
- Confirm request IDs correlate between Pages Function and FastAPI without logging credentials or personal content.
- Check 4xx/5xx rates, readiness failures, restart events, database usage, Redis quota and provider bandwidth/build usage.
- Run a documented synthetic check for health, readiness, Google challenge, CSRF, refresh and logout.
- Set a low-volume quota check. Never configure auto-upgrade or billing to recover from exhausted free quotas.
- Render free instances can sleep and have ephemeral local storage; record cold-start behavior and never use local disk for durable state.
- If monitoring/alerts cannot run within the approved free/no-card boundary, state the limitation; do not quietly introduce a paid service.

## 9. Rollback and stop conditions

Stop the acceptance exercise immediately on any of these:

- unexpected payment method, paid trial, paid plan, quota overage or auto-upgrade prompt;
- any production credential, bot, database, account or data appears in staging;
- Google subject/account linking mismatch;
- access/refresh token or secret appears in frontend storage, logs or browser-visible response;
- CSRF bypass, cookie scope leak, proxy-secret bypass or direct API access;
- webhook replay or concurrent duplicate dispatch;
- migration data loss, failed restore or schema mismatch;
- cross-user resource visibility or incorrect calculation output;
- unknown upstream redirects, caching of authenticated responses or CSP enforcement breakage.

Rollback procedure:

1. Disable the staging Pages deployment or point it back to the last known accepted commit.
2. Roll the Render service back to the last accepted deploy; do not roll back database schema blindly.
3. If a migration is destructive or irreversible, stop and restore only into a new isolated database from the verified backup; never overwrite production.
4. Revoke staging Google OAuth credentials and rotate staging proxy/webhook secrets if exposed.
5. Delete only the resources created for this staging exercise and verify no unrelated resource was changed.
6. Record the incident, affected commit/deploy, redacted request IDs, recovery result and unresolved risk.

## 10. Evidence report template

For every acceptance run, record:

| Field | Value |
| --- | --- |
| Environment | Staging |
| Backend/frontend commit | Full SHA |
| CI run | URL and result |
| Provider resource IDs | Non-secret IDs only |
| Deployment IDs | IDs and timestamps |
| Database revision | Before/after |
| Browser/device | Browser and version |
| Test case | Name |
| Result | Pass / Fail / Blocked |
| Evidence | Redacted request ID or screenshot reference |
| Operator | Account/role, no personal secrets |
| Notes | Failure, risk and follow-up issue |

## 11. Current blockers and explicit non-goals

- Phase 1 source integration is complete on `main` through Phase A PR #28; live staging/provider acceptance remains outstanding.
- The connected Render workspace was inspected and contains the unrelated Wanger-sec Free service; no Wanger Architect service, Render PostgreSQL or Render Key Value exists. The existing Wanger-sec resource was not modified.
- No staging Pages project or verified HTTPS origin. No Neon or Upstash resource has been provisioned.
- No staging Google OAuth Web client.
- No dedicated Telegram test bot/token.
- No isolated Neon or Upstash resources.
- No approved object-storage provider; document/file acceptance is out of scope.
- No verified encrypted backup destination or successful restore.
- No production monitoring/alerting.
- No live provider acceptance has been performed.

Phase 2 is complete only after the staging environment is provisioned within the approved no-card/free boundary, every mandatory acceptance item is evidenced, backup restore succeeds, and all stop conditions are cleared. A passing CI run alone is not Phase 2 acceptance.


## 12. Current Render Blueprint plan evidence (22 December 2026)

A read-only plan was generated for the existing Blueprint `exs-dckrgf29lscs73a80mjg`:
https://dashboard.render.com/blueprint/exs-dckrgf29lscs73a80mjg/sync/exe-dckrl9t9fdbs73auqdp0

The plan proposes one Free Docker web service in Frankfurt named `wanger-architect-staging-ld1d`, with auto-deploy disabled. It creates no database, Redis, disk or other service. Nine manual environment values are required. The plan is not approved and no resource has been provisioned.

The connected Render workspace already contains the unrelated `Wanger-sec` Free web service. Render Free instance-hours are shared across the workspace, so Wanger-sec usage reduces the allowance available to staging. Check current usage before approval; never add billing to extend the quota.

The Blueprint currently points to the Phase 2 preparation branch. Do not approve it while Phase 1 remains an unmerged draft stack. Before any future approval, retarget and re-plan against the exact reviewed `main` commit, then review the resulting resource plan and required values again.
