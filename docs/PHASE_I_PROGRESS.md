# Phase I — Release Infrastructure Progress

**Status: release tooling, operational automation and isolated staging simulation implemented. A real provider-backed staging deployment is not provisioned and is not being represented as complete.**

## Delivered

- Reconciled the hosting design: Cloudflare Pages + Pages Functions for the browser and same-origin API gateway; Render Free Frankfurt as a temporary FastAPI staging candidate; Neon Free PostgreSQL and Upstash Free Redis as staging candidates.
- Kept the `render.yaml` Blueprint isolated, Free-only, Frankfurt and auto-deploy disabled. No real provider secret is committed; its Google and Telegram values are explicitly invalid placeholders for fail-closed infrastructure smoke tests only.
- Added encrypted PostgreSQL custom-format backup using GPG AES-256, SHA-256 integrity sidecar and restrictive file permissions.
- Added a guarded restore helper: staging only, explicit confirmation phrase, database name ending in `_restore`, checksum verification and refusal to restore into a non-empty database.
- Added CI integration that creates an encrypted backup, restores it into a separate empty PostgreSQL database and verifies a known record.
- Added a low-volume synthetic HTTPS monitor for liveness and dependency readiness. It records status, latency and request ID and optionally sends an operations webhook alert.
- Added optional rate-limited application error alerts for unhandled 500s. The webhook must use HTTPS; payloads contain only request ID, HTTP method and exception type, never exception messages, request bodies, cookies or tokens. The webhook is disabled when unset.
- Added a scheduled GitHub Actions monitor. It safely skips until `STAGING_BASE_URL` is configured; `OPERATIONS_ALERT_WEBHOOK_URL` is an optional secret.
- Added a bounded k6 load-test workflow, manually triggered only, capped at five virtual users and 120 seconds. It rejects non-HTTPS/non-staging hostnames and requires typed confirmation. CI also runs a two-VU/four-second load simulation against the disposable API container.
- Added CodeQL security analysis for Python and JavaScript/TypeScript using the security-extended query suite.
- Extended CI to boot the Docker image against ephemeral PostgreSQL and Redis, verify liveness/readiness, and execute the same k6 test in a restricted localhost-only simulation mode. This is an isolated staging simulation, not a public deployment.
- Added manually triggered Cloudflare Pages frontend and Render API deployment workflows. Both require typed confirmations and staging-only resource identifiers; Pages deploys `main` to the `staging` branch, while Render deploys only through a hook whose service ID must match the configured staging service.
- Documented release, backup/restore, monitoring, alerting, load-test, security and rollback procedures.

## Hosting candidate

1. Cloudflare Pages + Pages Functions: static frontend and same-origin `/api/*` proxy.
2. Render Free Frankfurt: temporary API service only. It can sleep and shares free instance-hours with other workspace services.
3. Neon Free: PostgreSQL staging database.
4. Upstash Free: TLS Redis for non-durable coordination.
5. Object storage: no candidate has passed the no-card and durability review. Cloudflare R2 advertises a 10 GB-month free allowance, but its official setup requires activating an R2 subscription before buckets can be created. Cloudflare's November 25, 2026 CLI guidance requires an existing billing profile with a payment method on file; its billing policy also permits payment-method preauthorization for usage-based products. It is therefore not treated as a verified no-card option. See https://developers.cloudflare.com/changelog/post/2026-11-25-activate-pay-as-you-go-cli-mcp/ and https://developers.cloudflare.com/billing/understand/billing-policy/. Do not use Render ephemeral filesystem for user documents. See https://developers.cloudflare.com/r2/get-started/ and https://developers.cloudflare.com/r2/api/tokens/.

This is a candidate architecture, not proof that resources are deployed or guaranteed to remain free/available. Recheck provider terms before provisioning. No payment method, paid tier, paid trial, auto-upgrade or billing change is authorized.

## Live staging blocker

Provider inspection on 24 December 2026 found one unrelated `Wanger-sec` web service and two existing Wanger Architect staging datastores in the connected Render workspace: `wanger-architect-staging-db` (Free PostgreSQL 18, Frankfurt, available, created 23 December and expiring 22 January 2027) and `wanger-architect-staging-kv` (Free Key Value 8.1.13, Frankfurt, available, persistence off). A Wanger Architect API service now exists, but its first Render deployment failed with a non-zero exit code 127; the service is not yet confirmed live. No Cloudflare Pages project is connected. A fresh Render Blueprint `exs-dcm3li56e07s73c61eeg` was created and planned against main commit `688be517ddc0205571aa6cc3939696909d8188b3`; it is not approved or applied. Its plan adopts the existing PostgreSQL and Key Value resources and proposes one Free Frankfurt API service with auto-deploy disabled. No manual environment values are required. The exact plan is available at https://dashboard.render.com/blueprint/exs-dcm3li56e07s73c61eeg/sync/exe-dcm3lid6e07s73c61fk0. Approval is deliberately held until the user reviews this exact plan. The PostgreSQL IP allowlist is empty; a read-only query attempt was refused by the provider, so no allowlist was opened. Render metrics were available and showed no sustained active connections in the inspected window. The two datastores are not connected to an application service and are temporary test resources, not durable production infrastructure.

The Render Blueprint definition now adopts the existing Free Frankfurt PostgreSQL and Key Value resources by exact name and declares one Free API service with auto-deploy disabled and dependency readiness as its health check. Render generates unique application, proxy, webhook and file-maintenance secrets. The Google client ID and Telegram bot token are deliberately invalid placeholders: they make no real login or Telegram operation possible and must never be treated as provider acceptance. The staging-only local file-storage opt-in is for synthetic test data only; the API must not be used to store real user documents. The Pages origin, real OAuth client, dedicated test bot, S3-compatible object store and alert destination remain unconfigured. The Blueprint has not yet been created or applied in Render; a fresh plan must be reviewed before approval.

No staging URL or API service exists yet, so no live API TLS handshake, live provider backup, real-data restore, external alert delivery, Cloudflare Pages runtime test or live load test is claimed. CI uses ephemeral test dependencies and a local Docker container only. The existing Render datastores are real provider resources, but they do not by themselves constitute a deployed staging environment.

## Acceptance evidence

Exact-head automated evidence (commit `69c44f2`, 24 December 2026): CI passed with 237 backend tests (3 non-blocking deprecation warnings), 22 Playwright browser tests, 8 Pages proxy tests, Ruff, Mypy, Alembic upgrade/downgrade/re-upgrade, Docker build, Trivy image scan, local API liveness/readiness, encrypted backup/checksum/restore, and the bounded local k6 simulation. The local k6 run used at most 2 VUs for 4 seconds: 3,284 checks, 100% passed, 0 failures, p95 2.98 ms; this is a smoke simulation, not capacity certification. Gitleaks full-history scan, CodeQL and dependency audit also passed on the same head.

The manual k6 workflow must only run after a real isolated staging origin exists and typed confirmation is supplied.
- The scheduled monitor is active only after `STAGING_BASE_URL` and an optional alert secret are configured and a test alert is received.

See `docs/PHASE_I_ACCEPTANCE.md` and `docs/INFRASTRUCTURE_OPERATIONS.md`.


## Follow-up deployment attempt (24 December 2026)

The approved Render Blueprint created `wanger-architect-staging-api` (Free Frankfurt, auto-deploy disabled) and adopted the existing PostgreSQL/Key Value resources. Its first deployment built successfully but failed at runtime with exit code 127. The service is therefore not accepted as live; inspect the runtime command/image entrypoint and resolve the provider deploy before claiming staging readiness. The public marketing/preview static site is a separate Render Static Site and does not imply the API is healthy. Do not invite users to upload data until the API and durable storage/recovery gates pass.
