# Phase 2 — Staging Readiness Record

## Scope

This record tracks the move from source-level implementation to a real, isolated staging environment. Staging is not production and must not contain production accounts, bot tokens, database contents or credentials.

## Current repository baseline

- Shared React browser and Telegram Mini App frontend exists under `frontend/`.
- Cloudflare Pages same-origin `/api/*` proxy exists and has automated Node tests.
- FastAPI exposes liveness at `GET /api/v1/health` and PostgreSQL/Redis dependency readiness at `GET /api/v1/ready`.
- Requests receive a validated or generated `X-Request-ID`; completion logs record method, path, status and duration without query strings or bodies. The logging filter redacts tokens, cookies, Telegram credentials and common secret fields.
- Readiness checks PostgreSQL and Redis connectivity.
- Alembic migrations currently include `0001_initial_schema` through `0007_ai_conversations`.
- CI has passed backend tests, PostgreSQL migration, Docker build, frontend typecheck/build, proxy tests and Playwright E2E. These checks do not prove a live provider deployment.
- No Wanger Architect staging service, Neon database, Upstash Redis database, Cloudflare Pages project, staging Google OAuth client or staging Telegram bot has been provisioned in the connected accounts inspected for this phase.

## Staging topology selected for planning

| Component | Planned service | Purpose |
| --- | --- | --- |
| Browser + same-origin API gateway | Cloudflare Pages + Pages Functions | Same-origin browser API and secure cookie boundary |
| FastAPI + Telegram webhook | Render Free Web Service, Frankfurt | Temporary staging API only; sleeps when idle |
| PostgreSQL | Neon Free | Durable staging data; no production data |
| Redis | Upstash Free | Non-durable nonce, rate-limit and coordination state |

No paid tier, paid trial, card-required service, auto-upgrade or payment method is permitted for this staging phase. Stop if a provider requests a card or proposes a charge. Render Free PostgreSQL and Free Key Value are deliberately excluded because of expiry/ephemeral-data constraints.

## Prepared Render service blueprint

`render.yaml` describes one Render Free Docker web service:
- service name: `wanger-architect-staging`;
- region: Frankfurt;
- source branch: `phase-2-staging-readiness`;
- auto-deploy: disabled;
- liveness health check: `/api/v1/health`; dependency readiness: `/api/v1/ready`.
- database, Redis, application, proxy, Google and Telegram settings are manual secret/environment entries.

The blueprint is a plan only. No Render service is created until its planned resource changes and any cost implications are reviewed and explicitly approved. Because Render Free does not support pre-deploy commands or SSH, the staging-only Docker command runs `alembic upgrade head` before Uvicorn starts; the image must include `alembic.ini` and `migrations/`. This behavior is not acceptable as the production migration strategy. Manual environment values must be entered directly in Render's dashboard or secret manager; do not paste secret values into chat or GitHub.

## Operations runbook

`docs/STAGING_OPERATIONS_RUNBOOK.md` now documents health/readiness semantics, request correlation, log redaction, PostgreSQL backup and isolated restore verification, Redis recovery behavior, monitoring/alerting requirements and incident boundaries. The procedures are prepared but no live backup, restore or alert test has been executed.

## Security correction in this phase

Staging already required a strong `PAGES_PROXY_SECRET`, but Production did not. The API proxy middleware only enforces the trusted proxy header when a secret is configured, so a Production environment with the default empty secret would accept direct API requests. This phase makes a unique 32+ character `PAGES_PROXY_SECRET` mandatory in both Staging and Production and adds configuration and middleware regression tests for both environments.

## Environment variable handling

Required for the Render API service:
- `APP_ENV=staging`
- `APP_SECRET_KEY`: random high-entropy secret, 32+ characters.
- `PAGES_PROXY_SECRET`: separate random high-entropy secret, 32+ characters.
- `DATABASE_URL`: Neon PostgreSQL URL using the SQLAlchemy asyncpg driver format.
- `REDIS_URL`: Upstash TLS Redis URL (`rediss://...`).
- `GOOGLE_CLIENT_ID`: staging Google OAuth Web client ID.
- `TELEGRAM_BOT_TOKEN`: dedicated staging test bot token.
- `TELEGRAM_WEBHOOK_SECRET`: random 32+ character secret.
- `TELEGRAM_MINI_APP_URL`: final HTTPS Pages URL.
- `CORS_ORIGINS`: exact HTTPS Pages origin, no wildcard.

For Cloudflare Pages Function environment:
- `API_ORIGIN`: HTTPS Render staging API origin, server-side only.
- `API_PROXY_SECRET`: same value as Render `PAGES_PROXY_SECRET`, entered directly into Cloudflare secret storage.

For the Pages build:
- `VITE_API_BASE_URL`: leave empty to use same-origin `/api/*`.
- `VITE_GOOGLE_CLIENT_ID`: public OAuth Web client ID only. No client secret, bot token, database URL or proxy secret may use a `VITE_*` variable.

Do not generate or commit secret values in this repository. Prefer generating them inside the relevant provider dashboard or a local password manager and entering them directly into provider secret storage.

## Acceptance matrix

| Check | Current status | Evidence required |
| --- | --- | --- |
| Backend tests and type/lint checks | Automated pass | CI run on the staging-readiness PR |
| PostgreSQL migrations | Automated pass in CI | Staging `alembic current` at revision 0007 |
| Docker image build | Automated pass in CI | CI run on exact branch head |
| Frontend build and Playwright | Automated pass | CI run on exact branch head |
| Cloudflare Pages Function runtime | Blocked | Deployed Pages project and live request/cookie tests |
| Render API service | Blocked | Approved blueprint sync, successful deploy and health/readiness |
| Neon database | Blocked | Dedicated free project, connection and migration verification |
| Upstash Redis | Blocked | Dedicated free database, TLS connection and rate-limit/nonce checks |
| Google OAuth | Blocked | Dedicated staging OAuth client and real browser login |
| Telegram Mini App | Blocked | Dedicated test bot, BotFather URL and real initData validation |
| Telegram webhook | Blocked | Dedicated staging webhook registration and delivery/retry test |
| Browser cookies/CSRF | Blocked | Chrome, Firefox and Safari checks against deployed Pages hostname |
| Backup/restore | Blocked | Execute the staging dump and restore procedure in `docs/STAGING_OPERATIONS_RUNBOOK.md` against a separate restore target |
| Monitoring/alerts | Partial code support; live acceptance blocked | Verify request-ID trace, dependency failure detection, provider quota alerts and a tested notification route |

## Release safety

- Never register or change a production Telegram webhook.
- Never point staging at production PostgreSQL or Redis.
- Never enable AI or configure an AI provider in staging as part of this phase.
- Never deploy to `main` or production from this branch.
- Do not claim provider acceptance from mocks or CI.
- Do not mark backup/restore complete until a restore has been executed and verified.
- Keep CSP Report-Only until live Google and Telegram embedding tests are clean.
- Keep the service on the free plan; stop before any billing transition.

## Exit criteria

Phase 2 is complete only when:
1. The isolated staging resources are provisioned on approved free tiers.
2. The Render API is healthy and ready with PostgreSQL and Redis.
3. Alembic is at the expected head revision and a staging restore has been tested.
4. Cloudflare Pages serves the frontend and same-origin API proxy in the actual runtime.
5. Google login, browser refresh/CSRF/logout and device session behavior pass manually.
6. Telegram Mini App login, identity linking and webhook delivery/retry pass with a dedicated test bot.
7. Logs, monitoring, quota visibility and alerting are verified.
8. All acceptance evidence is recorded without secrets or personal data.

Anything that requires account signup, provider-side secrets, billing decisions or human verification remains explicitly blocked until performed through the provider's secure dashboard.


## Render account inspection and latest plan (22 December 2026)

The connected Render workspace was inspected read-only:
- Existing service: `Wanger-sec`, Free web service in Oregon. It was not changed.
- No Render PostgreSQL instances or Key Value instances exist in the workspace.
- No Wanger Architect service exists yet.
- Existing Blueprint: `exs-dckrgf29lscs73a80mjg`, auto-sync disabled, branch `phase-2-staging-readiness`.

A fresh read-only Blueprint plan completed successfully:
- Sync: `exe-dckrl9t9fdbs73auqdp0`.
- Planned action: create exactly one new Free Docker web service, `wanger-architect-staging-ld1d`, in Frankfurt.
- Auto-deploy: disabled; health check: `/api/v1/ready`.
- No database, Redis, paid resource, disk or other service is included.
- Nine manual environment values are still required.
- The plan has **not** been approved and no Wanger Architect resource has been provisioned.

Review URL: https://dashboard.render.com/blueprint/exs-dckrgf29lscs73a80mjg/sync/exe-dckrl9t9fdbs73auqdp0

Render Free instance-hours are shared across the workspace. Because the existing Wanger-sec service is also on Free, its usage can reduce the hours available to staging. Check workspace usage before approving; do not assume the new service can remain awake continuously. A free-tier limit must result in a pause, not a billing upgrade.

## Additional staging configuration validation

Staging and Production configuration now fail closed unless:
- `DATABASE_URL` uses the asynchronous `postgresql+asyncpg://` driver and contains a host.
- `REDIS_URL` uses TLS via `rediss://` and contains a host.
- `CORS_ORIGINS` contains at least one exact HTTPS origin without credentials, path, query or fragment.
- `APP_SECRET_KEY` and `PAGES_PROXY_SECRET` are different values.

Regression tests cover plaintext Redis, a synchronous PostgreSQL URL, insecure CORS origins and reused application/proxy secrets. These checks complement the existing minimum secret-length and non-wildcard CORS checks.


## Detailed acceptance and operator gates

See `docs/PHASE_2_STAGING_ACCEPTANCE.md` for the detailed deployment order, exact provider environment variables, live Google/Telegram acceptance matrix, backup/restore gates, monitoring, rollback and evidence template. This detailed plan complements rather than replaces this readiness summary and the provider-specific procedures in `docs/PROVIDER_ACCEPTANCE_RUNBOOK.md`.

Phase 1 source integration is complete on `main` through Phase A PR #28. Staging provisioning still requires an exact target commit, explicit confirmation of the intended Render workspace and review of a fresh resource plan. Provider dashboard secrets must be entered directly by the operator; never paste secret values into chat or GitHub.


## Status reconciliation after Phase A (23 December 2026)

The former stacked implementation PRs were consolidated and merged into `main` through PR #28. The old statement that Phase 1 remained an unmerged draft stack is superseded. Current main baseline at the start of Phase B preparation was `23e27b1d52abf64c1468d0b8e9c77f456d12f452`.

The application-level account and access code is present. This does not change the provider acceptance table: no live Wanger Architect staging service, Pages project, staging database/cache, Google OAuth client or Telegram test bot has been evidenced as provisioned. The existing Render Blueprint resource still requires workspace confirmation and a new plan against the current `main` source before approval.

See `docs/PHASE_B_ACCOUNT_ACCESS_REPORT.md` for the current audit, sandbox coverage and blockers.
